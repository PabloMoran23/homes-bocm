"""Valdepolo official notices and planning feeds."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL = "https://www.aytovaldepolo.es/ayuntamiento/tablon-de-anuncios/"
ARCHIVE = MUNICIPAL + "indexOld.html"
BOARD = "https://aytovaldepolo.sedelectronica.es/board/"
PLAU = "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
UA = "homes-municipio-valdepolo/1.0"


def _iso_dmy(value: str) -> str | None:
    value = " ".join(value.split())
    english = re.search(r"\b([A-Za-z]{3})\s+(\d{1,2})\s+\d{2}:\d{2}:\d{2}\s+\w+\s+(\d{4})\b", value)
    if english:
        months = {name: index for index, name in enumerate(
            "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
        try:
            return datetime(int(english.group(3)), months[english.group(1).title()], int(english.group(2))).date().isoformat()
        except (ValueError, KeyError):
            return None
    for fmt in ("%a %b %d %H:%M:%S %Z %Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_archive_page(document: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse one official legacy archive page and its official pagination links."""
    soup = BeautifulSoup(document, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for a in soup.select("a[href]"):
        href = a.get("href", "")
        target = urljoin(page_url, href)
        parsed = urlparse(target)
        if (parsed.hostname != "www.aytovaldepolo.es" or
                not parsed.path.startswith("/_contenidos/tablon-de-anuncios/") or
                not parsed.path.lower().endswith((".html", ".htm"))):
            continue
        title = a.get_text(" ", strip=True)
        if not title:
            continue
        container = a.find_parent("li")
        if container is None:
            container = next((node for node in a.parents if node.name == "div" and
                              set(node.get("class", [])) & {"par", "impar"}), a.parent)
        date_text = ""
        if container:
            date_node = container.select_one(".fecha, time")
            if date_node:
                date_text = date_node.get("datetime") or date_node.get_text(" ", strip=True)
            if not date_text:
                match = re.search(r"Fecha de publicación:\s*(.+?)(?:$|\s{2,})", container.get_text(" ", strip=True), re.I)
                if match:
                    date_text = match.group(1)
        canonical = target.split("#", 1)[0]
        identity = hashlib.sha256(canonical.encode()).hexdigest()[:20]
        rows[canonical] = {
            "id": f"valdepolo-webarchive-{identity}", "fuente": "web_municipal_archivo",
            "url": canonical, "url_tablero": page_url, "titulo": title,
            "fecha_publicacion": _iso_dmy(date_text) if date_text else None,
        }
    pages = []
    for a in soup.select("a[href]"):
        text = a.get_text(" ", strip=True).lower()
        if text in {"siguiente »", "siguiente", "next"}:
            target = urljoin(page_url, a["href"])
            if urlparse(target).hostname == "www.aytovaldepolo.es" and urlparse(target).path == urlparse(ARCHIVE).path:
                pages.append(target)
    return list(rows.values()), pages


def enrich_archive_record(record: dict[str, Any], document: str) -> dict[str, Any]:
    """Retain descriptive and attachment metadata exposed by each archived notice."""
    soup = BeautifulSoup(document, "html.parser")
    main = soup.select_one(".par, .impar, .contenido, article, #content") or soup.body or soup
    description = main.get_text(" ", strip=True)
    record["descripcion"] = description or None
    attachments = []
    for a in main.select("a[href]"):
        url = urljoin(record["url"], a["href"])
        if url == record["url"]:
            continue
        attachments.append({"titulo": a.get_text(" ", strip=True) or None, "url": url})
    if attachments:
        record["adjuntos"] = attachments
    for label, field in (("Expediente", "expediente"), ("Procedimiento", "procedimiento"),
                         ("Categoría", "categoria"), ("Categoria", "categoria")):
        match = re.search(rf"{label}\s*:\s*([^|;]+)", description, re.I)
        if match:
            record[field] = match.group(1).strip()
    return record


def parse_plau(document: str) -> list[dict[str, Any]]:
    """Parse the dedicated Valdepolo record list in the Junta PLAU."""
    soup = BeautifulSoup(document, "html.parser")
    text = soup.get_text(" ", strip=True)
    if "VALDEPOLO" not in text.upper() or "Código INE: 24180" not in text:
        raise ValueError("PLAU response does not identify Valdepolo (INE 24180)")
    rows: dict[str, dict[str, Any]] = {}
    for tr in soup.select("tr"):
        cells = [x.get_text(" ", strip=True) for x in tr.select("th,td")]
        if len(cells) < 5 or not re.fullmatch(r"\d{2}/\d{2}/\d{4}", cells[2]):
            continue
        date_pub = datetime.strptime(cells[2], "%d/%m/%Y").date().isoformat()
        date_agreement = datetime.strptime(cells[3], "%d/%m/%Y").date().isoformat() if re.fullmatch(r"\d{2}/\d{2}/\d{4}", cells[3]) else None
        links = [urljoin("https://servicios.jcyl.es", a["href"]) for a in tr.select("a[href]") if "cDocId=" in a["href"]]
        doc_id = next((re.search(r"cDocId=(\d+)", u).group(1) for u in links if "ldoc_files.do" in u), None)
        if not doc_id:
            continue
        row_url = f"https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId={doc_id}"
        rows[doc_id] = {
            "id": f"valdepolo-plau-{doc_id}", "municipio": "Valdepolo", "codigo_ine": "24180",
            "titulo": cells[4], "tipo": "planeamiento_urbanistico", "instrumento": cells[1],
            "fecha_publicacion": date_pub, "fecha_acuerdo": date_agreement,
            "url": row_url, "inventory_url": PLAU + "?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=24&municipio=180",
            "source": "Junta de Castilla y León PLAU", "origen": "archivo_planeamiento_municipal",
            "publication_ready": False, "geometry_status": "No se ofrece geometría en el registro documental",
        }
    if not rows:
        raise ValueError("PLAU Valdepolo listing has no document records")
    return list(rows.values())


class ValdepoloAyuntamientoAdapter(AyuntamientoAdapter):
    """Shared Gestiona board plus all pages of the official municipal archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.aytovaldepolo.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)),
                           insecure_ssl=self.config.get("insecure_ssl") is True)
        session = requests.Session()
        headers = {"User-Agent": UA}
        archives: dict[str, dict[str, Any]] = {}
        next_url: str | None = ARCHIVE
        seen: set[str] = set()
        archive_truncated = False
        pages = 0
        while next_url:
            if next_url in seen:
                archive_truncated = True
                break
            seen.add(next_url)
            pages += 1
            try:
                response = session.get(next_url, timeout=30, headers=headers)
                response.raise_for_status()
                if urlparse(response.url).hostname != "www.aytovaldepolo.es":
                    raise ValueError("unexpected archive redirect")
                found, following = parse_archive_page(response.text, response.url)
            except Exception:
                archive_truncated = True
                break
            for record in found:
                try:
                    detail = session.get(record["url"], timeout=30, headers=headers)
                    detail.raise_for_status()
                    if urlparse(detail.url).hostname != "www.aytovaldepolo.es":
                        raise ValueError("unexpected archive detail redirect")
                    enrich_archive_record(record, detail.text)
                except Exception:
                    archive_truncated = True
                archives.setdefault(record["id"], record)
            next_url = following[0] if following else None
            if len(following) > 1:
                archive_truncated = True
                break
            if pages >= 40 and next_url:
                archive_truncated = True
                break
        union = {row["id"]: row for row in board.anuncios}
        union.update({key: value for key, value in archives.items() if key not in union})
        return BoardResult(board_url=board.board_url, anuncios=list(union.values()),
                           clicks=board.clicks + max(0, pages - 1),
                           truncated=board.truncated or archive_truncated)

    def _projects(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLAU, params={"bInfoPublica": "N", "pager.sortname": "fPublicacion",
            "pager.sortindex": "-3", "provincia": "24", "municipio": "180"}, timeout=30,
            headers={"User-Agent": UA})
        response.raise_for_status()
        rows = parse_plau(response.text)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLAU, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
