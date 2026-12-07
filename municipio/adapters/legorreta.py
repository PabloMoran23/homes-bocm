"""Public notice capture for Legorreta's municipal board and official archive."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://www.legorreta.eus/es/ayuntamiento/tablon-de-anuncios"
OTHER_MUNICIPAL_LISTS = {
    "https://www.legorreta.eus/es/ayuntamiento/oferta-laboral?catid%5B0%5D=29&view=frontlist": "Oferta laboral",
    "https://www.legorreta.eus/es/ayuntamiento/normativa-municipal?catid%5B0%5D=49&view=frontlist": "Normativa municipal",
}
ARCHIVE_URL = "https://udal.egoitza.gipuzkoa.eus/PortalV/7.00/DocsPublicos.aspx"
ARCHIVE_HOME = "https://udal.egoitza.gipuzkoa.eus/PortalV/7.00/Default.aspx?entidad=52&idioma=es-ES"
ARCHIVE_TYPES = {"66": "Edictos municipales", "72": "Bando"}
USER_AGENT = "homes-municipio-anuncios/1.0"


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _date(value: str) -> str | None:
    value = _clean(value)
    for fmt in ("%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _stable_id(source: str, document: str) -> str:
    digest = hashlib.sha256(f"{source}|{document}".encode("utf-8")).hexdigest()[:24]
    return f"legorreta-{digest}"


def parse_board_page(
    page: str,
    source_url: str = BOARD_URL,
    default_category: str = "Tablón de anuncios",
) -> list[dict[str, Any]]:
    """Parse all notice cards from the published municipal board page."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for card in soup.select(".filecontent"):
        link = card.select_one("h3 a[href]")
        if not link:
            continue
        title = _clean(link.get("title") or link.get_text(" ", strip=True))
        url = urljoin(source_url, link["href"])
        match = re.search(r"/files/(\d+)/[^/]+/(\d+)/", urlparse(url).path)
        if not match:
            continue
        doc_id = match.group(2)
        date_node = card.select_one(".file-dated")
        date_text = date_node.get_text(" ", strip=True).partition(":")[2] if date_node else ""
        desc_node = card.select_one(".file-desc")
        container = card.find_parent(class_="dropfiles-content")
        category = _clean(str(container.get("data-category-name") or "")) if container else ""
        category = category or default_category
        rec = {
            "id": _stable_id("legorreta-publication", doc_id),
            "fuente": "legorreta_tablon",
            "sede": "www.legorreta.eus",
            "documento_id": doc_id,
            "url": url,
            "titulo": title,
            "fecha_publicacion": _date(date_text),
            "categoria": category,
            "descripcion": _clean(desc_node.get_text(" ", strip=True)) if desc_node else None,
            "adjuntos": [{"titulo": title, "url": url}],
            "raw": {
                "categoria_original": category,
                "categoria_id": container.get("data-category") if container else match.group(1),
                "fecha_texto": _clean(date_text),
            },
        }
        records.setdefault(rec["id"], rec)
    # Some exposed municipal lists use the Dropfiles table layout instead of
    # cards. Capture the full table rows, including employment notices.
    for row in soup.select("table.mediaTable tbody tr"):
        link = row.select_one("a.title[href*='/files/']") or row.select_one("a[href*='/files/']")
        if not link:
            continue
        url = urljoin(source_url, link["href"])
        match = re.search(r"/files/(\d+)/[^/]+/(\d+)/", urlparse(url).path)
        if not match:
            continue
        title = _clean(link.get("title") or link.get_text(" ", strip=True))
        description = row.select_one(".file_desc, .file-desc")
        cat_id = match.group(1)
        rec = {
            "id": _stable_id("legorreta-publication", match.group(2)),
            "fuente": "legorreta_tablon",
            "sede": urlparse(source_url).netloc,
            "documento_id": match.group(2),
            "url": url,
            "titulo": title,
            "fecha_publicacion": None,
            "categoria": default_category,
            "descripcion": _clean(description.get_text(" ", strip=True)) if description else None,
            "adjuntos": [{"titulo": title, "url": url}],
            "raw": {"categoria_original": default_category, "categoria_id": cat_id},
        }
        records.setdefault(rec["id"], rec)
    return list(records.values())


def _category_links(page: str) -> list[tuple[str, str]]:
    soup = BeautifulSoup(page, "html.parser")
    found = {}
    for link in soup.select(".dropfilescategory.catlink[data-idcat]"):
        category_id = str(link.get("data-idcat") or "").strip()
        name = _clean(link.get_text(" ", strip=True))
        if category_id:
            found.setdefault(category_id, name or f"Categoría {category_id}")
    return list(found.items())


def _category_url(source_url: str, category_id: str) -> str:
    parsed = urlparse(source_url)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}?" + urlencode(
        {"view": "frontlist", "catid[0]": category_id}
    )


def _planning_groups(page: str) -> list[tuple[str, str, str]]:
    soup = BeautifulSoup(page, "html.parser")
    groups = []
    for section in soup.select(".dropfiles-content[data-category]"):
        heading = section.select_one(".categories-head h2")
        category_id = str(section.get("data-category") or "").strip()
        title = _clean(heading.get_text(" ", strip=True)) if heading else ""
        if category_id and title and re.search(r"pgou|plan|normas subsidiarias|modificaci[oó]n puntual", title, re.I):
            groups.append((category_id, title, str(section)))
    return groups


def parse_archive_page(page: str, source_url: str, *, year: int | None = None) -> list[dict[str, Any]]:
    """Parse one result page from the Gipuzkoa e-sede public-document archive."""
    soup = BeautifulSoup(page, "html.parser")
    results = soup.select_one("#ctl00_cphPrincipal_divResultados")
    if results is None:
        raise ValueError(f"Respuesta sin lista de documentos: {source_url}")
    records: dict[str, dict[str, Any]] = {}
    for row in results.select("#ctl00_cphPrincipal_gvListadoDocumentos tr"):
        cells = row.find_all("td", recursive=False)
        if not cells:
            continue
        text = [_clean(cell.get_text(" ", strip=True)) for cell in cells]
        link = row.select_one("a[id$='_hlnkDescargaDocumento'][href]")
        if not link:
            continue
        attachment_url = urljoin(source_url, link["href"])
        # The archive's first cell is the original expediente; the download
        # filename is the attachment link text and often carries useful detail.
        expediente = text[0] if text else ""
        attachment = _clean(link.get_text(" ", strip=True))
        title = next((v for v in text[1:] if v and v != attachment), attachment)
        # Rows contain expediente, title/description and attachment filename;
        # preserve the complete source row instead of guessing its semantics.
        identity = expediente or attachment_url
        category = ARCHIVE_TYPES.get(parse_qs(urlparse(source_url).query).get("t", [""])[0], "Documento público")
        rec = {
            "id": _stable_id("gipuzkoa-archive", identity),
            "fuente": "legorreta_archivo_oficial",
            "sede": "udal.egoitza.gipuzkoa.eus",
            "documento_id": expediente or None,
            "url": source_url,
            "titulo": title,
            "expediente": expediente or None,
            "fecha_publicacion": None,
            "categoria": category,
            "descripcion": " | ".join(v for v in text[1:] if v and v != attachment) or None,
            "adjuntos": [{"titulo": attachment, "url": attachment_url}],
            "raw": {"categoria_original": category, "fila_original": text, "anio_archivo": year},
        }
        records.setdefault(rec["id"], rec)
    return list(records.values())


def _available_years(page: str) -> list[int]:
    soup = BeautifulSoup(page, "html.parser")
    years = set()
    for button in soup.select("input[type=submit][name$='btnVerAnno'][value]"):
        try:
            years.add(int(button["value"]))
        except ValueError:
            continue
    return sorted(years)


def _archive_query(doc_type: str, year: int) -> str:
    return ARCHIVE_URL + "?" + urlencode(
        {"t": doc_type, "entidad": "52", "y": str(year), "buscar": "1", "idioma": "es-ES"}
    )


def _next_page_post(page: str, current_page: int) -> tuple[str, str] | None:
    """Return the next WebForms postback target/argument, if a later page exists."""
    soup = BeautifulSoup(page, "html.parser")
    results = soup.select_one("#ctl00_cphPrincipal_divResultados")
    if results is None:
        return None
    pages = []
    for anchor in soup.select("a[id*='custPager'][href^='javascript:__doPostBack']"):
        m = re.search(r"__doPostBack\('([^']+)','([^']*)'\)", anchor.get("href", ""))
        n = re.search(r"\d+", anchor.get_text(" ", strip=True))
        if m and n:
            pages.append((int(n.group()), m.group(1), m.group(2)))
    later = [item for item in pages if item[0] > current_page]
    if not later:
        return None
    _, target, argument = min(later)
    return target, argument


class LegorretaAyuntamientoAdapter(AyuntamientoAdapter):
    """All municipal-board notices plus the official Gipuzkoa e-sede archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        notices: dict[str, dict[str, Any]] = {}
        truncated = False
        clicks = 0

        response = session.get(board_url, timeout=35)
        response.raise_for_status()
        board_rows = parse_board_page(response.text, response.url)
        for rec in board_rows:
            notices.setdefault(rec["id"], rec)
        if not board_rows:
            raise ValueError(f"El tablón oficial no contiene tarjetas de anuncios: {board_url}")

        def capture_category_tree(root_url: str, root_html: str) -> None:
            nonlocal truncated
            pending = _category_links(root_html)
            visited: set[str] = set()
            while pending:
                category_id, category_name = pending.pop(0)
                category_url = _category_url(root_url, category_id)
                if category_url in visited:
                    continue
                if len(visited) >= 200:
                    truncated = True
                    return
                visited.add(category_url)
                try:
                    category_response = session.get(category_url, timeout=35)
                    category_response.raise_for_status()
                except requests.RequestException:
                    truncated = True
                    continue
                for rec in parse_board_page(category_response.text, category_response.url, category_name):
                    notices.setdefault(rec["id"], rec)
                pending.extend(_category_links(category_response.text))

        capture_category_tree(response.url, response.text)

        # These exposed municipal lists carry older employment notices and
        # municipal rules. They are separate from procurement and the general BOP.
        for list_url, list_name in OTHER_MUNICIPAL_LISTS.items():
            try:
                list_response = session.get(list_url, timeout=35)
                list_response.raise_for_status()
                list_rows = parse_board_page(list_response.text, list_response.url)
                for rec in list_rows:
                    rec["fuente"] = "legorreta_lista_municipal"
                    rec["raw"]["lista_original"] = list_name
                    rec["categoria"] = rec["raw"].get("categoria_original") or list_name
                    notices.setdefault(rec["id"], rec)
                if "normativa-municipal" in list_url:
                    capture_category_tree(list_response.url, list_response.text)
            except (requests.RequestException, ValueError):
                truncated = True

        # The Diputación's public archive is independent of the current board.
        # It exposes year indexes for the edict and bando document classes.
        try:
            archive_home = session.get(ARCHIVE_HOME, timeout=35)
            archive_home.raise_for_status()
        except requests.RequestException:
            return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=clicks, truncated=True)
        for doc_type in ARCHIVE_TYPES:
            index_url = ARCHIVE_URL + "?" + urlencode({"entidad": "52", "idioma": "es-ES"})
            try:
                index_response = session.get(index_url, timeout=35)
                index_response.raise_for_status()
            except requests.RequestException:
                truncated = True
                continue
            form = BeautifulSoup(index_response.text, "html.parser").select_one("form#aspnetForm")
            if form is None:
                truncated = True
                continue
            search_data = {
                field.get("name"): field.get("value", "")
                for field in form.select("input[name]")
            }
            search_data.update({
                "ctl00$cphPrincipal$ddlListaTipos1": doc_type,
                "ctl00$cphPrincipal$btnBuscarConFiltro": "Buscar",
            })
            try:
                search_response = session.post(index_url, data=search_data, timeout=35)
                search_response.raise_for_status()
            except requests.RequestException:
                truncated = True
                continue
            years = _available_years(search_response.text)
            if not years:
                # The archive can have a legitimate empty category; confirm via
                # the rendered result list before treating it as complete.
                if "divResultados" not in search_response.text:
                    truncated = True
                continue
            for year in years:
                current_url = _archive_query(doc_type, year)
                try:
                    archive_response = session.get(current_url, timeout=35)
                    archive_response.raise_for_status()
                except requests.RequestException:
                    truncated = True
                    continue
                page_html = archive_response.text
                visited_pages: set[int] = set()
                seen_page_rows: set[frozenset[str]] = set()
                current_page = 1
                while True:
                    if current_page in visited_pages:
                        truncated = True
                        break
                    visited_pages.add(current_page)
                    try:
                        archive_rows = parse_archive_page(page_html, current_url, year=year)
                    except ValueError:
                        truncated = True
                        break
                    page_row_ids = frozenset(rec["id"] for rec in archive_rows)
                    if not page_row_ids or page_row_ids in seen_page_rows:
                        truncated = True
                        break
                    seen_page_rows.add(page_row_ids)
                    for rec in archive_rows:
                        notices.setdefault(rec["id"], rec)
                    postback = _next_page_post(page_html, current_page)
                    if not postback:
                        break
                    if clicks >= 100:
                        truncated = True
                        break
                    target, argument = postback
                    form = BeautifulSoup(page_html, "html.parser").select_one("form#aspnetForm")
                    data = {field.get("name"): field.get("value", "") for field in form.select("input[name]")} if form else {}
                    if form:
                        for select in form.select("select[name]"):
                            option = select.select_one("option[selected]")
                            if option:
                                data[select["name"]] = option.get("value", "")
                    data["__EVENTTARGET"] = target
                    data["__EVENTARGUMENT"] = argument
                    try:
                        page_response = session.post(current_url, data=data, timeout=35)
                    except requests.RequestException:
                        truncated = True
                        break
                    clicks += 1
                    if not page_response.ok:
                        truncated = True
                        break
                    page_html = page_response.text
                    if not page_html:
                        truncated = True
                        break
                    current_page += 1

        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=clicks, truncated=truncated)

    # This municipality has no separate verified planning-feed adapter. Keep
    # the standard interface available while the manifest disables those feeds.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        response = session.get(BOARD_URL, timeout=35)
        response.raise_for_status()
        groups = _planning_groups(response.text)
        if not groups:
            raise ValueError(f"El inventario municipal ya no expone grupos de planeamiento: {BOARD_URL}")
        projects = []
        for category_id, title, section_html in groups:
            documents: dict[str, dict[str, Any]] = {}
            for record in parse_board_page(section_html, response.url, title):
                documents.setdefault(record["id"], {
                    "titulo": record["titulo"], "url": record["url"],
                    "fecha_publicacion": record.get("fecha_publicacion"),
                })
            pending = _category_links(section_html)
            visited: set[str] = set()
            while pending:
                child_id, child_name = pending.pop(0)
                child_url = _category_url(response.url, child_id)
                if child_url in visited:
                    continue
                if len(visited) >= 100:
                    raise ValueError("El árbol de planeamiento supera el límite de páginas")
                visited.add(child_url)
                child = session.get(child_url, timeout=35)
                child.raise_for_status()
                for record in parse_board_page(child.text, child.url, child_name):
                    documents.setdefault(record["id"], {
                        "titulo": record["titulo"], "url": record["url"],
                        "fecha_publicacion": record.get("fecha_publicacion"),
                    })
                pending.extend(_category_links(child.text))
            projects.append({
                "id": f"legorreta-proy-{category_id}",
                "municipio": "Legorreta",
                "codigo_ine": "20052",
                "titulo": title,
                "tipo": "planeamiento_urbanistico",
                "fecha": None,
                "fecha_publicacion": None,
                "url": BOARD_URL,
                "source": "ayuntamiento",
                "origen": "inventario_planeamiento_municipal",
                "documentos": list(documents.values()),
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "El inventario municipal no aporta geometría georreferenciada del proyecto",
            })
        self._write_rows(out_jsonl, projects)
        return {"status": "ok", "rows": len(projects), "source": BOARD_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    @staticmethod
    def _write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
