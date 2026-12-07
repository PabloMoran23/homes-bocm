"""Public notice and planning capture for Campoo de Enmedio."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BASE = "https://www.campoodeenmedio.org"
BOARD = "https://campoodeenmedio.sedelectronica.es/board/"
BANDOS = "https://www.campoodeenmedio.org/notice/"
URBANISMO = "https://www.campoodeenmedio.org/urbanismo/"
_DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_DETAIL_ID = re.compile(r"[?&]Id_contenido=(\d+)", re.I)


def _iso_dates(text: str) -> list[str]:
    out = []
    for day, month, year in _DATE.findall(text):
        try:
            value = date(int(year), int(month), int(day)).isoformat()
        except ValueError:
            continue
        if value not in out:
            out.append(value)
    return out


def _norm(text: str) -> str:
    value = unicodedata.normalize("NFKD", unescape(text)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def _title_key(text: str) -> str:
    return " ".join(sorted(_norm(text).split()))


def _repair_text(text: str) -> str:
    # A few municipal CMS rows were stored as UTF-8 but decoded once as Latin-1.
    try:
        return text.encode("latin-1").decode("utf-8") if "Ã" in text else text
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def _soup(page: bytes | str) -> BeautifulSoup:
    # The municipal CMS declares conflicting UTF-8 and ISO-8859-1 meta tags;
    # the delivered bytes are UTF-8, so decode before BeautifulSoup's detector.
    if isinstance(page, bytes):
        page = page.decode("utf-8", errors="replace")
    return BeautifulSoup(page, "html.parser")


def _fetch(url: str, timeout: int = 30) -> bytes:
    request = Request(url, headers={"User-Agent": "homes-municipio-campoo-de-enmedio/1.0"})
    with urlopen(request, timeout=timeout) as response:
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError(f"respuesta demasiado grande: {url}")
        return body


def _save_evidence(directory: str | None, url: str, body: bytes) -> None:
    if not directory:
        return
    target = Path(directory) / "campoo-de-enmedio" / "pages"
    target.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(url.encode()).hexdigest()[:16]
    (target / f"{key}.html").write_bytes(body)


def parse_notice_list(page: bytes | str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse one official Bandos page and its explicit pagination links."""
    soup = _soup(page)
    rows: list[dict[str, Any]] = []
    for box in soup.select(".cont-resto-contenido"):
        anchor = box.find("a", href=_DETAIL_ID)
        if not anchor:
            continue
        href = urljoin(page_url, unescape(anchor.get("href", "")))
        match = _DETAIL_ID.search(href)
        title = _repair_text(" ".join(anchor.stripped_strings))
        if not match or not title:
            continue
        rows.append({"documento_id": match.group(1), "titulo": title, "url": href})
    page_links = []
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, unescape(anchor.get("href", "")))
        parsed = urlparse(href)
        if parsed.path.endswith("/notice/index.php") and parse_qs(parsed.query).get("p"):
            page_links.append(href)
    return rows, list(dict.fromkeys(page_links))


def parse_notice_detail(page: bytes | str, url: str, summary: dict[str, Any]) -> dict[str, Any]:
    soup = _soup(page)
    wrapper = soup.select_one(".todo") or soup
    body = wrapper.select_one(".contenido") or wrapper.select_one(".content") or wrapper
    text = " ".join(body.stripped_strings)
    date_node = body.select_one(".fecha2")
    dates = _iso_dates(" ".join(date_node.stripped_strings) if date_node else text)
    title_node = body.select_one("#titulo-contenido h2") or body.select_one("h2")
    title = _repair_text(" ".join(title_node.stripped_strings)) if title_node else summary["titulo"]
    files = []
    official_links = []
    for anchor in wrapper.select("a[href]"):
        href = urljoin(url, unescape(anchor.get("href", "")))
        label = " ".join(anchor.stripped_strings)
        if "registro_desc.php" in href or urlparse(href).path.lower().endswith((".pdf", ".doc", ".docx", ".odt")):
            files.append({"titulo": label or None, "url": href})
        elif href.startswith("https://") and urlparse(href).netloc != urlparse(BASE).netloc:
            official_links.append({"titulo": label or None, "url": href})
    # Keep useful body text while avoiding the repeated site header and footer.
    description = text
    if date_node:
        description = description.replace(" ".join(date_node.stripped_strings), "", 1)
    if title_node:
        description = description.replace(title, "", 1)
    description = description.strip()
    return {
        "id": f"campoo-bando-{summary['documento_id']}",
        "fuente": "web_municipal_bandos",
        "sede": urlparse(BASE).netloc,
        "documento_id": summary["documento_id"],
        "url": url,
        "titulo": title,
        "fecha_publicacion": dates[0] if dates else None,
        "categoria": "Bandos",
        "descripcion": description or None,
        "adjuntos": files,
        "enlaces_oficiales": official_links,
    }


def _parse_planning_page(page: bytes | str) -> list[dict[str, Any]]:
    soup = _soup(page)
    entries = []
    for anchor in soup.select(".cont-resto-contenido a[href]"):
        title = _repair_text(" ".join(anchor.stripped_strings))
        if not title or "[ver m" in title.lower():
            continue
        href = urljoin(URBANISMO, unescape(anchor.get("href", "")))
        if not urlparse(href).path.endswith("ampliar.php"):
            continue
        ident = parse_qs(urlparse(href).query).get("Id_contenido", [""])[0]
        if not ident:
            continue
        entries.append({"id": f"campoo-plan-{ident}", "titulo": title, "url": href, "documento_id": ident})
    return entries


class CampooDeEnmedioAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or BASE)

    def read_anuncios(self, board_url: str) -> BoardResult:
        evidence_dir = self.config.get("evidence_dir")
        # Preserve a raw first-page snapshot as evidence; Gestiona reader performs
        # the authoritative session-aware pagination and row extraction.
        source_truncated = False
        try:
            board_snapshot = _fetch(board_url)
            _save_evidence(evidence_dir, board_url, board_snapshot)
        except (HTTPError, URLError, OSError, ValueError):
            source_truncated = True
        try:
            managed = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        except Exception:  # noqa: BLE001 - continue with the other official archive
            managed = BoardResult(board_url=board_url, anuncios=[], clicks=0, truncated=True)
            source_truncated = True
        by_title: dict[str, dict[str, Any]] = {_title_key(row.get("titulo", "")): row for row in managed.anuncios}
        visited: set[str] = set()
        pages = [BANDOS]
        index = 0
        current_number = 1
        truncated = managed.truncated or source_truncated
        while index < len(pages):
            page_url = pages[index]
            index += 1
            if page_url in visited:
                truncated = True
                break
            visited.add(page_url)
            try:
                body = _fetch(page_url)
            except (HTTPError, URLError, OSError, ValueError):
                truncated = True
                break
            _save_evidence(evidence_dir, page_url, body)
            summaries, pagination = parse_notice_list(body, page_url)
            if not summaries:
                truncated = True
                break
            for summary in summaries:
                detail_url = summary["url"]
                try:
                    detail = _fetch(detail_url)
                except (HTTPError, URLError, OSError, ValueError):
                    truncated = True
                    continue
                _save_evidence(evidence_dir, detail_url, detail)
                record = parse_notice_detail(detail, detail_url, summary)
                key = _title_key(record["titulo"])
                if key in by_title:
                    existing = by_title[key]
                    existing["adjuntos"] = list({x["url"]: x for x in (existing.get("adjuntos", []) + record["adjuntos"])}.values())
                    if record.get("fecha_publicacion") and not existing.get("fecha_publicacion"):
                        existing["fecha_publicacion"] = record["fecha_publicacion"]
                    existing["fuentes_adicionales"] = [record["url"]]
                else:
                    by_title[key] = record
            page_nums = [int(parse_qs(urlparse(url).query)["p"][0]) for url in pagination]
            following_pages = [number for number in page_nums if number > current_number]
            if following_pages:
                following = min(following_pages)
                if following > 100:
                    truncated = True
                    break
                pages.append(urljoin(BANDOS, f"index.php?p={following}"))
                current_number = following
        return BoardResult(board_url=board_url, anuncios=list(by_title.values()), clicks=managed.clicks + len(visited), truncated=truncated)

    def _planning_records(self) -> list[dict[str, Any]]:
        body = _fetch(URBANISMO)
        _save_evidence(self.config.get("evidence_dir"), URBANISMO, body)
        listed = _parse_planning_page(body)
        records: list[dict[str, Any]] = []
        for item in listed:
            item["titulo"] = _repair_text(item["titulo"])
            title = _norm(item["titulo"])
            if title == "planeamiento":
                subpage = _fetch(item["url"])
                _save_evidence(self.config.get("evidence_dir"), item["url"], subpage)
                records.extend(_parse_planning_page(subpage))
            elif any(term in title for term in ("pgou", "plan parcial", "modificacion puntual", "planeamiento")):
                records.append(item)
        if not records:
            raise ValueError("El listado oficial de Urbanismo ya no expone registros de planeamiento")
        for record in records:
            detail = _fetch(record["url"])
            _save_evidence(self.config.get("evidence_dir"), record["url"], detail)
            soup = _soup(detail)
            content = soup.select_one(".todo .content") or soup.select_one(".content") or soup
            record["descripcion"] = _repair_text(" ".join(content.stripped_strings))
            record["url_documento"] = record["url"]
            record.update({"municipio": "Campoo de Enmedio", "codigo_ine": "39027", "tipo": "planeamiento", "fase": None,
                           "fecha": None, "fecha_publicacion": None, "fecha_aprob": None, "source": "ayuntamiento",
                           "lat": None, "lon": None, "geometry": None, "publication_ready": False,
                           "geometry_status": "No se publica geometría georreferenciada en la ficha oficial."})
            links = []
            for anchor in content.select("a[href]"):
                href = urljoin(record["url"], unescape(anchor.get("href", "")))
                if "registro_desc.php" in href or urlparse(href).path.lower().endswith(".pdf"):
                    links.append(href)
            record["adjuntos"] = list(dict.fromkeys(links))
        return records

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning_records()
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": URBANISMO, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public municipal licence register."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
