"""Public municipal notice board and archive reader for Riós."""
from __future__ import annotations

import hashlib
import re
import time
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://concelloderios.sedelectronica.gal/board"
BANDOS = "https://concelloderios.gal/category/bandos-gl/"
EDICTOS = "https://concelloderios.gal/category/edictos-gl/"
SIOTUGA_INVENTORY = "https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=32071"
UA = "homes-municipio-rios/1.0"


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
        if not m:
            return None
        try:
            return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
        except ValueError:
            return None


def _id(source: str, url: str) -> str:
    return f"rios-{source}-" + hashlib.sha256(url.encode()).hexdigest()[:24]


def parse_board(page: str, board_url: str = BOARD) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for tr in soup.select("table.AdvertisementBoardListPanel tr"):
        cells = {" ".join(td.get("class", [])): td for td in tr.select("td")}
        title_cell = cells.get("class_name")
        title = title_cell.get_text(" ", strip=True) if title_cell else ""
        if not title:
            continue
        link = title_cell.select_one("a[href]")
        url = urljoin(board_url, link["href"]) if link else board_url
        get = lambda key: cells[key].get_text(" ", strip=True) if key in cells else ""
        rec: dict[str, Any] = {
            "id": _id("sede", url), "fuente": "sede_rios", "sede": urlparse(board_url).netloc,
            "url": url, "titulo": title, "expediente": get("class_folderCode") or None,
            "procedimiento": get("class_folderName") or None,
            "categoria": get("class_boardCategory") or None,
            "descripcion": get("class_description") or None,
            "fecha_publicacion": _iso(get("class_dateFrom")),
            "fecha_fin": _iso(get("class_endDate") or get("class_dateTo")),
        }
        rec["adjuntos"] = [{"titulo": title, "url": url}] if link else []
        rows.append(rec)
    return rows


def parse_archive(page: str, page_url: str, source: str) -> tuple[list[dict[str, Any]], list[str], bool]:
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for article in soup.select("article"):
        link = article.select_one("h1 a[href], h2 a[href], h3 a[href], a[rel=bookmark][href]")
        if not link or not link.get_text(" ", strip=True):
            continue
        title = link.get_text(" ", strip=True)
        url = urljoin(page_url, link["href"])
        if urlparse(url).hostname != "concelloderios.gal":
            continue
        published = article.select_one("time[datetime]")
        description = article.select_one(".entry-content, .excerpt, .entry-summary")
        attachments = []
        for a in article.select("a[href]"):
            href = urljoin(url, a["href"])
            if re.search(r"\.(pdf|docx?|xlsx?|odt|ods)(?:$|\?)", urlparse(href).path, re.I):
                attachments.append({"titulo": a.get_text(" ", strip=True) or Path(urlparse(href).path).name, "url": href})
        rows.append({
            "id": _id(source, url), "fuente": f"arquivo_{source}", "sede": "concelloderios.gal",
            "url": url, "titulo": title,
            "fecha_publicacion": _iso(published.get("datetime") if published else None),
            "descripcion": description.get_text(" ", strip=True) if description else None,
            "categoria": source, "adjuntos": attachments,
        })
    next_links = [urljoin(page_url, a["href"]) for a in soup.select("a[href]")
                  if a.get_text(" ", strip=True) in {"→", "Siguiente", "Next"} or "next" in a.get("class", [])]
    empty = bool(re.search(r"nada encontrado|nada atopado|no encontramos", soup.get_text(" ", strip=True), re.I))
    return rows, next_links, empty


def enrich_notice(row: dict[str, Any], page: str) -> dict[str, Any]:
    """Read the public municipal post for its full text and attached files."""
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one(".entry-content, .post-content, .entry-body")
    if content:
        row["descripcion"] = content.get_text(" ", strip=True) or row.get("descripcion")
        attachments = row.setdefault("adjuntos", [])
        known = {item["url"] for item in attachments}
        for a in content.select("a[href]"):
            href = urljoin(row["url"], a["href"])
            if re.search(r"\.(pdf|docx?|xlsx?|odt|ods)(?:$|\?)", urlparse(href).path, re.I) and href not in known:
                attachments.append({"titulo": a.get_text(" ", strip=True) or Path(urlparse(href).path).name, "url": href})
                known.add(href)
    return row


class RiosAyuntamientoAdapter(AyuntamientoAdapter):
    """Union del tablón electrónico e dos dous arquivos oficiais municipais."""
    def __init__(self, slug: str = "rios", config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://concelloderios.sedelectronica.gal")
        self.fetch = (config or {}).get("fetch") or self._fetch
        self.delay = float((config or {}).get("request_delay_s", 0.1))

    @staticmethod
    def _fetch(url: str) -> str:
        response = requests.get(url, timeout=30, headers={"User-Agent": UA})
        response.raise_for_status()
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        all_rows: dict[str, dict[str, Any]] = {}
        canonical_urls: set[str] = set()
        pages = 0
        truncated = False
        page = self.fetch(board_url)
        pages += 1
        board_rows = parse_board(page, board_url)
        for row in board_rows:
            canonical_urls.add(row["url"].split("?", 1)[0])
            all_rows[row["id"]] = row
        if not board_rows and "AdvertisementBoardListPanel" not in page:
            raise RuntimeError(f"A resposta non é o taboleiro municipal: {board_url}")

        for source, start in (("bandos", BANDOS), ("edictos", EDICTOS)):
            pending = [start]
            seen: set[str] = set()
            empty_confirmed = False
            source_count = 0
            while pending:
                url = pending.pop(0)
                if url in seen:
                    truncated = True
                    break
                if pages >= 250:
                    truncated = True
                    break
                seen.add(url)
                time.sleep(self.delay)
                body = self.fetch(url)
                pages += 1
                rows, next_links, empty = parse_archive(body, url, source)
                empty_confirmed = empty_confirmed or empty
                for row in rows:
                    canonical = row["url"].split("?", 1)[0]
                    if canonical in canonical_urls:
                        continue
                    canonical_urls.add(canonical)
                    all_rows.setdefault(row["id"], row)
                    source_count += 1
                pending.extend(link for link in next_links if link not in seen and link not in pending)
            # A category page with neither records nor explicit empty state may be a failed listing.
            if not seen or (source_count == 0 and not empty_confirmed):
                truncated = True
        # The archive index only provides summaries. Visit every exposed post
        # page to preserve its full notice text and documents.
        for row in list(all_rows.values()):
            if row.get("fuente") not in {"arquivo_bandos", "arquivo_edictos"}:
                continue
            if pages >= 500:
                truncated = True
                break
            time.sleep(self.delay)
            try:
                row = enrich_notice(row, self.fetch(row["url"]))
                pages += 1
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        import json
        rows = rows or []
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # SIOTUGA is the Xunta's municipal planning inventory; the municipal
        # page explicitly links to it as the source for Riós' PXOM.
        page = self.fetch(SIOTUGA_INVENTORY)
        if "32071" not in page or "inv=1" not in SIOTUGA_INVENTORY:
            raise RuntimeError(f"SIOTUGA no confirmou a ficha urbanística de Riós: {SIOTUGA_INVENTORY}")
        rows = [{
            "id": "rios-planeamiento-pxom-32071",
            "municipio": "Riós",
            "titulo": "Plan general de ordenación municipal",
            "tipo": "planeamiento_urbanistico",
            "fecha": "2001-11-30",
            "fecha_aprob": "2001-11-30",
            "url": SIOTUGA_INVENTORY,
            "source": "siotuga_xunta",
            "origen": "inventario_municipal_planeamiento",
        }]
        return self._write(out_jsonl, rows)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]: return self._write(out_jsonl)
    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]: return self.backfill_licencias(out_jsonl)
    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]: return self.backfill_proyectos(out_jsonl)
