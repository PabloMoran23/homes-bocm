"""Official Santa Cruz de Mudela notice boards (municipality and Diputación mirror)."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=043"
MUNICIPAL_ARCHIVE_URL = "https://ayuntamiento.stacruzmudela.org/anuncios-oficiales/"
MUNICIPAL_TABLON_PAGE = "https://ayuntamiento.stacruzmudela.org/tablon-de-edictos-digital/"
MAX_PAGES = 100
MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}
_FILE_RE = re.compile(r"['\"]nombreArchivo['\"]\s*:\s*['\"]([A-Za-z0-9._-]+\.pdf)['\"]", re.I)


def _iso_date(value: str) -> str | None:
    """Convert the eTablón's documented English month date to ISO, if present."""
    m = re.search(r"(\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})", value)
    if not m or m.group(2).lower() not in MONTHS:
        return None
    try:
        return date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    except ValueError:
        return None


def parse_board_page(page_html: str, board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse one eTablón result page without filtering by origin or category."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows: list[dict[str, Any]] = []
    for tr in soup.select("tr.rich-table-row"):
        cells = tr.select("td.rich-table-cell")
        if len(cells) < 5:
            continue
        link = tr.select_one("a.publicacion")
        title = link.get_text(" ", strip=True) if link else cells[0].get_text(" ", strip=True)
        # Sello de tiempo is a source link, not part of the published title.
        title = re.sub(r"\s*Sello de tiempo\s*$", "", title, flags=re.I).strip()
        description, origin, category = (c.get_text(" ", strip=True) for c in cells[1:4])
        validity = cells[4].get_text(" ", strip=True)
        dates = re.findall(r"\d{1,2}\s+[A-Za-z]{3}\s+\d{4}", validity)
        file_match = _FILE_RE.search(str(link) if link else "")
        filename = file_match.group(1) if file_match else None
        if not title or not filename:
            continue
        identity = filename.lower()
        # The source exposes the PDF through a JSF POST button rather than a
        # direct href; link to the public board and retain its exact filename.
        row_url = board_url
        rows.append({
            "id": f"etablon-043-{identity[:-4]}",
            "fuente_original": "eTablón municipal (Diputación de Ciudad Real)",
            "entidad_id": "043",
            "documento_id": identity,
            "url": row_url,
            "titulo": title,
            "descripcion": description or None,
            "origen": origin or None,
            "categoria": category or None,
            "fecha_desde": _iso_date(dates[0]) if dates else None,
            "fecha_hasta": _iso_date(dates[1]) if len(dates) > 1 else None,
            "archivo": filename,
            # Downloads are JSF form POSTs; the stable public board URL plus
            # document filename preserves the source's advertised attachment.
            "adjuntos": [{"nombre": filename, "url": row_url}],
        })
    return rows


def parse_municipal_archive(page_html: str, page_url: str = MUNICIPAL_ARCHIVE_URL) -> list[dict[str, Any]]:
    """Parse the municipality's separately maintained official PDF archive."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows = []
    seen: set[str] = set()
    for block in soup.select(".wp-block-file"):
        link = block.select_one("a[href]")
        if link is None:
            continue
        url = urljoin(page_url, link["href"])
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.hostname != "ayuntamiento.stacruzmudela.org" or not parsed.path.lower().endswith(".pdf"):
            continue
        if url in seen:
            continue
        seen.add(url)
        title = link.get_text(" ", strip=True)
        if not title:
            # Some WordPress file blocks have an icon anchor followed by the
            # visible linked title in the same block.
            title = block.get_text(" ", strip=True)
        if not title:
            title = parsed.path.rsplit("/", 1)[-1]
        filename = parsed.path.rsplit("/", 1)[-1]
        rows.append({
            "id": "scm-web-" + hashlib.sha256(url.encode()).hexdigest()[:20],
            "fuente_original": "Ayuntamiento de Santa Cruz de Mudela — Anuncios Oficiales",
            "url": page_url,
            "url_documento": url,
            "titulo": title,
            "descripcion": None,
            "categoria": None,
            "procedimiento": None,
            "archivo": filename,
            "adjuntos": [{"nombre": filename, "url": url}],
        })
    return rows


def _next_archive_page(page_html: str, page_url: str) -> str | None:
    soup = BeautifulSoup(page_html, "html.parser")
    for link in soup.select('a[rel="next"], a.next, .wp-pagenavi a.nextpostslink, .pagination a.next'):
        candidate = urljoin(page_url, str(link.get("href") or ""))
        if urlsplit(candidate).hostname == "ayuntamiento.stacruzmudela.org" and candidate != page_url:
            return candidate
    return None


def _has_next_page(page_html: str) -> bool:
    soup = BeautifulSoup(page_html, "html.parser")
    pager = soup.select_one("div.rich-datascr")
    if not pager:
        return False
    for cell in pager.select("td.rich-datascr-button"):
        label = cell.get_text(" ", strip=True)
        if label in {">", "»", "›"} and "dsbld" not in " ".join(cell.get("class", [])):
            return True
    return False


def _form_state(page_html: str) -> tuple[str, dict[str, str], str, str, str]:
    soup = BeautifulSoup(page_html, "html.parser")
    form = soup.select_one("form[id]")
    if form is None:
        raise ValueError("La respuesta de eTablón no incluye formulario de navegación")
    data = {str(item.get("name")): str(item.get("value") or "") for item in form.select("input[name]")}
    for select in form.select("select[name]"):
        selected = select.select_one("option[selected]") or select.select_one("option")
        data[str(select["name"])] = str(selected.get("value") or "") if selected else ""
    viewstate = data.get("javax.faces.ViewState")
    scroll = soup.select_one("div.rich-datascr[id]")
    if not viewstate or scroll is None:
        raise ValueError("La respuesta de eTablón no expone ViewState o paginador")
    return str(form["id"]), data, viewstate, str(scroll["id"]), str(form.get("action") or board_url)


def _updated_html(response_text: str, previous_html: str) -> str:
    """Unwrap RichFaces partial responses; accept full HTML for proxy variants."""
    if "<ajax-response" not in response_text:
        return response_text
    import xml.etree.ElementTree as ET
    try:
        root = ET.fromstring(response_text)
    except ET.ParseError:
        return response_text
    soup = BeautifulSoup(previous_html, "html.parser")
    for component in root.findall("component"):
        if not component.text or not component.get("id"):
            continue
        target = soup.find(id=component.get("id"))
        fragment = BeautifulSoup(unescape(component.text), "html.parser")
        replacement = fragment.find(id=component.get("id"))
        if target is not None and replacement is not None:
            target.replace_with(replacement)
    state = root.find("state")
    if state is not None and state.text:
        hidden = soup.select_one('input[name="javax.faces.ViewState"]')
        if hidden is not None:
            hidden["value"] = state.text
    return str(soup)


def _collect_pages(session: Any, board_url: str, first_html: str, *, max_pages: int = MAX_PAGES) -> BoardResult:
    by_id: dict[str, dict[str, Any]] = {}
    page_html = first_html
    seen_pages: set[tuple[str, ...]] = set()
    pages = 0
    truncated = False
    while True:
        rows = parse_board_page(page_html, board_url)
        signature = tuple(row["id"] for row in rows)
        if not rows or signature in seen_pages:
            truncated = bool(rows)
            break
        seen_pages.add(signature)
        for row in rows:
            by_id.setdefault(row["id"], row)
        pages += 1
        if not _has_next_page(page_html):
            break
        if pages >= max_pages:
            truncated = True
            break
        form_id, data, viewstate, scroll_id, action_path = _form_state(page_html)
        current_page = int(re.search(r"(\d+)$", scroll_id).group(1)) if re.search(r"(\d+)$", scroll_id) else 0
        # RichFaces datascroller's page value is one-based. The first page may
        # be encoded in the active numeric button, else use the next page.
        active = BeautifulSoup(page_html, "html.parser").select_one("td.rich-datascr-act")
        if active and active.get_text(strip=True).isdigit():
            current_page = int(active.get_text(strip=True))
        next_page = current_page + 1
        data.update({
            form_id: form_id,
            scroll_id: str(next_page),
            "ajaxSingle": scroll_id,
            "AJAXREQUEST": form_id,
            "AJAX:EVENTS_COUNT": "1",
            "javax.faces.ViewState": viewstate,
        })
        action = urljoin(board_url, action_path)
        try:
            response = session.post(action, data=data, headers={
                "Faces-Request": "partial/ajax", "AJAXREQUEST": form_id,
                "Accept": "text/xml, text/html, */*",
            }, timeout=40)
            response.raise_for_status()
            page_html = _updated_html(response.text, page_html)
            if not parse_board_page(page_html, board_url):
                truncated = True
                break
        except requests.RequestException:
            truncated = True
            break
    return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, pages - 1), truncated=truncated)


class SantaCruzDeMudelaAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the dedicated Diputación eTablón mirror for entity 043."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://ayuntamiento.stacruzmudela.org/")

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlsplit(board_url).scheme != "https" or "entidad=043" not in board_url:
            raise ValueError("Se requiere el eTablón oficial de Santa Cruz de Mudela (entidad=043)")
        session = requests.Session()
        response = session.get(board_url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-santa-cruz-de-mudela/1.0")}, timeout=40)
        response.raise_for_status()
        tablon = _collect_pages(session, board_url, response.text)
        combined = {row["id"]: row for row in tablon.anuncios}
        truncated = tablon.truncated
        archive_url: str | None = MUNICIPAL_ARCHIVE_URL
        seen_archive_pages: set[str] = set()
        archive_pages = 0
        while archive_url:
            if archive_url in seen_archive_pages or archive_pages >= MAX_PAGES:
                truncated = True
                break
            seen_archive_pages.add(archive_url)
            try:
                archive_response = session.get(archive_url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-santa-cruz-de-mudela/1.0")}, timeout=40)
                archive_response.raise_for_status()
            except requests.RequestException:
                truncated = True
                break
            for row in parse_municipal_archive(archive_response.text, archive_url):
                combined.setdefault(row["id"], row)
            archive_pages += 1
            archive_url = _next_archive_page(archive_response.text, archive_url)
        return BoardResult(board_url=board_url, anuncios=list(combined.values()), clicks=tablon.clicks + max(0, archive_pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"status": "disabled", "reason": "No se ha verificado un feed oficial de proyectos/planeamiento"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"status": "disabled", "reason": "Sin registro público verificado de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
