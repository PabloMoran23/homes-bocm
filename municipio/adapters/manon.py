"""Mañón municipal notice board and SIOTUGA planning record."""
from __future__ import annotations

import hashlib
import json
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

BOARD = "https://sede.manon.es/sxc/es/informacion/tablon/index.html"
BOARD_GL = "https://sede.manon.es/sxc/gl/informacion/tablon/index.html"
SIOTUGA = "https://siotuga.xunta.gal/siotuga/urb?lang=es_ES"
PXOM_ORDER = "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/MANON/documents/28004no001.pdf"
_DETAIL = re.compile(r"^/sxc/(?:es|gl)/informacion/tablon/(.+\.html)$", re.I)
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_EXPEDIENTE = re.compile(r"\bEXP(?:EDIENTE)?\s*[:.]\s*([^\s;]+)", re.I)
_DEPARTMENTS = {
    "ALCALDÍA", "ALCALDIA", "SECRETARÍA", "SECRETARIA", "SECRETARÍA GENERAL",
    "SECRETARIA GENERAL", "INTERVENCIÓN", "INTERVENCION", "SECRETARÍA-INTERVENCIÓN",
    "SECRETARIA-INTERVENCION", "SECRETARÍA - INTERVENCIÓN", "SECRETARIA - INTERVENCION",
}


def _iso(value: str) -> str | None:
    match = _DMY.fullmatch(value.strip())
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_listing(html: str, page_url: str = BOARD) -> list[dict[str, Any]]:
    """Extract every notice card in one official board/archive response."""
    soup = BeautifulSoup(html, "html.parser")
    rows: list[dict[str, Any]] = []
    for card in soup.select(".noticia"):
        link = card.select_one("h3 a[href]")
        if not link:
            continue
        href = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(href)
        match = _DETAIL.fullmatch(parsed.path)
        if (parsed.scheme != "https" or parsed.hostname != "sede.manon.es" or not match
                or ".." in parsed.path or parsed.query or parsed.fragment):
            continue
        paragraphs = card.find_all("p", recursive=False)
        title = next((p.get_text(" ", strip=True) for p in paragraphs if "fecha" not in p.get("class", [])), "")
        if not title:
            continue
        date_text = next((p.get_text(" ", strip=True) for p in paragraphs if "fecha" in p.get("class", [])), "")
        heading = link.get("title", "").strip() or link.get_text(" ", strip=True)
        is_legacy_department = heading.upper() in _DEPARTMENTS
        record_id = "manon-" + hashlib.sha256(href.encode("utf-8")).hexdigest()[:24]
        rows.append({
            "id": record_id,
            "fuente": "sede_manon",
            "url": href,
            "titulo": title if is_legacy_department or "/ANUNCIO_" in parsed.path.upper() else heading,
            "fecha_publicacion": _iso(date_text),
            "categoria": heading if is_legacy_department or ("/ANUNCIO_" in parsed.path.upper() and heading.upper() != "VER NOTICIA") else None,
            "documento_id": match[1].removesuffix(".html"),
            **({"descripcion": title} if not is_legacy_department and "/ANUNCIO_" not in parsed.path.upper() else {}),
        })
    return rows


def enrich_notice(record: dict[str, Any], html: str, page_url: str | None = None) -> dict[str, Any]:
    """Add only metadata explicitly exposed by the notice detail page."""
    soup = BeautifulSoup(html, "html.parser")
    section = soup.select_one(".fondoContendor")
    if section is None:
        raise ValueError("Notice detail has no content container")
    result = dict(record)
    heading = section.select_one("h2")
    heading_text = heading.get_text(" ", strip=True) if heading else ""
    is_announcement = "/ANUNCIO_" in urlparse(result["url"]).path.upper()
    if is_announcement and heading_text:
        result["categoria"] = heading_text
    elif heading_text.upper() in _DEPARTMENTS:
        result["categoria"] = heading_text
    elif heading_text:
        result["titulo"] = heading_text
    title_node = section.select_one("p.top40")
    if title_node and title_node.get_text(" ", strip=True) and (is_announcement or heading_text.upper() in _DEPARTMENTS):
        result["titulo"] = title_node.get_text(" ", strip=True)
    paragraphs = [p.get_text(" ", strip=True) for p in section.select("p")]
    for paragraph in paragraphs:
        match = _EXPEDIENTE.search(paragraph)
        if match:
            result["expediente"] = match.group(1).rstrip(".,")
            break
    body = []
    for paragraph in paragraphs:
        text = paragraph.strip()
        if not text:
            continue
        if title_node and text == title_node.get_text(" ", strip=True):
            if is_announcement or heading_text.upper() in _DEPARTMENTS:
                continue
        if _EXPEDIENTE.search(text):
            continue
        body.append(text)
    if body:
        result["descripcion"] = "\n".join(body)
    attachments = []
    source_url = page_url or result["url"]
    for link in section.select("a[href]"):
        href = urljoin(source_url, link.get("href", ""))
        parsed = urlparse(href)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != "sede.manon.es":
            continue
        label = link.get_text(" ", strip=True)
        if "/downloads/Tablon/" in parsed.path:
            attachments.append({"titulo": label or None, "url": href})
    if attachments:
        result["adjuntos"] = attachments
    return result


def _page_numbers(html: str, base_url: str) -> list[tuple[int, str]]:
    soup = BeautifulSoup(html, "html.parser")
    found = []
    for link in soup.select(".pagination a[href]"):
        href = urljoin(base_url, link["href"])
        match = re.search(r"[?&]page=(\d+)", href)
        if match and urlparse(href).hostname == "sede.manon.es":
            found.append((int(match.group(1)), href))
    return sorted(set(found))


class ManonAyuntamientoAdapter(AyuntamientoAdapter):
    MAX_LIST_PAGES = 100
    MAX_ARCHIVE_ROWS = 5000
    REQUEST_DELAY_S = 0.08

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sede.manon.es")

    @staticmethod
    def parse_listing(html: str, page_url: str = BOARD) -> list[dict[str, Any]]:
        return parse_listing(html, page_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the public paginated board and its date-filtered archive."""
        if urlparse(board_url).hostname != "sede.manon.es":
            raise ValueError("Unexpected Mañón board host")
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-anuncios/1.0"})
        records: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        truncated = False
        try:
            first = session.get(board_url, timeout=30)
            first.raise_for_status()
            page_html = first.text
            pages = [(1, first.url)] + [item for item in _page_numbers(page_html, first.url) if item[0] != 1]
            if len(pages) > self.MAX_LIST_PAGES:
                pages = pages[:self.MAX_LIST_PAGES]
                truncated = True
            for number, page_url in pages:
                page_key = f"GET {page_url}"
                if page_key in visited:
                    truncated = True
                    continue
                visited.add(page_key)
                if number == 1:
                    current_html = page_html
                else:
                    time.sleep(self.REQUEST_DELAY_S)
                    response = session.get(page_url, timeout=30)
                    response.raise_for_status()
                    current_html = response.text
                rows = parse_listing(current_html, page_url)
                if not rows:
                    truncated = True
                for row in rows:
                    records.setdefault(row["id"], row)

            # The public archive date form returns all matches (unpaginated) and
            # is required because the ordinary listing exposes only its latest 100.
            archive = session.post(
                first.url,
                data={"search": "search", "startDate": "01/01/1900", "endDate": date.today().strftime("%d/%m/%Y")},
                headers={"Referer": first.url},
                timeout=45,
            )
            archive.raise_for_status()
            visited.add(f"POST {archive.url}")
            archive_rows = parse_listing(archive.text, archive.url)
            if not archive_rows:
                truncated = True
            if len(archive_rows) >= self.MAX_ARCHIVE_ROWS:
                truncated = True
            for row in archive_rows:
                records.setdefault(row["id"], row)
        except requests.RequestException as exc:
            if not records:
                raise RuntimeError(f"Official notice board unavailable: {exc}") from exc
            truncated = True

        # Detail pages publish the authoritative title, section/department, file
        # links and sometimes an expediente/description.
        for index, record in enumerate(list(records.values())):
            if index:
                time.sleep(self.REQUEST_DELAY_S)
            try:
                response = session.get(record["url"], timeout=30)
                response.raise_for_status()
                record.update(enrich_notice(record, response.text, response.url))
                visited.add(f"GET {response.url}")
            except (requests.RequestException, ValueError):
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=len(visited), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # SIOTUGA's official current-planning inventory verifies the municipal
        # PXOM and its definitive approval date. No project geometry is inferred.
        row = {
            "id": "manon-proy-siotuga-pxom-2016",
            "municipio": "Mañón",
            "codigo_ine": "15044",
            "titulo": "Plan xeral de ordenación municipal de Mañón",
            "tipo": "plan general de ordenación municipal",
            "fase": "aprobación definitiva",
            "fecha": None,
            "fecha_aprob": "2016-05-18",
            "url": SIOTUGA,
            "url_documento": PXOM_ORDER,
            "source": "Xunta de Galicia - SIOTUGA",
            "origen": "planeamiento_general_vigente",
            "publication_ready": False,
            "geometry_status": "SIOTUGA publica cartografía WMS; no se incorporan coordenadas ni geometría.",
        }
        result = self._write(Path(out_jsonl), [row])
        return {**result, "source": SIOTUGA, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(Path(out_jsonl), []), "disabled": True, "reason": "No se verificó un registro público municipal de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
