"""Read El Pinar's current Gestiona board and its official legacy archive."""
from __future__ import annotations

import hashlib
import html
import re
from datetime import date
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://transparencia.aytoelpinar.org/publico/tablon"
ORDINANCES_URL = "https://transparencia.aytoelpinar.org/publico/ordenanzas"
ARCHIVE_MAX_PAGES = 1000
_EVENT = re.compile(r"(?:__doPostBack|WebForm_PostBackOptions)\(['\"]([^'\"]+)['\"]")
_DATE = re.compile(r"\((\d{8})\)")
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso_compact(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return date(int(value[:4]), int(value[4:6]), int(value[6:8])).isoformat()
    except (ValueError, TypeError):
        return None


def _iso_dmy(value: str | None) -> str | None:
    match = _DMY.match((value or "").strip())
    if not match:
        return None
    day, month, year = (int(x) for x in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_archive_page(page: str, page_url: str = ARCHIVE_URL) -> tuple[list[dict[str, Any]], str | None]:
    """Return all archive cards and the public ASP.NET next-page event target."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    for link in soup.select('a[id*="edictosListView"][id$="descripcionLinkButton"]'):
        label = link.get_text(" ", strip=True)
        event = _EVENT.search(link.get("href", ""))
        if not event:
            continue
        # ASP.NET command indexes are not document IDs: use the card's public
        # details route encoded in the companion details link instead.
        card = link.find_parent("div", class_="image-box")
        if card is None:
            card = link.parent
            while card and card.name not in ("div", "article", "li"):
                card = card.parent
        description_node = card.select_one("p.margin-clear") if card else None
        description = description_node.get_text(" ", strip=True) if description_node else ""
        card_text = card.get_text(" ", strip=True) if card else label
        details = card.select_one('a[href*="WebForm_PostBackOptions"]') if card else None
        detail_path = None
        if details:
            path_match = re.search(r'"(/publico/edictos/[^"\']+)"', details.get("href", ""))
            if path_match:
                detail_path = path_match.group(1)
        if not detail_path:
            path_match = re.search(r'"(/publico/edictos/[^"\']+)"', link.get("href", ""))
            detail_path = path_match.group(1) if path_match else None
        if not detail_path:
            path_match = re.search(r'"(/publico/edictos/[^"\']+)"', str(card or ""))
            detail_path = path_match.group(1) if path_match else None
        if not detail_path:
            continue
        document_id = detail_path.rstrip("/").split("/")[-1]
        date_match = _DATE.search(label)
        title = description or re.sub(r"^Anuncio:\s*", "", label, flags=re.I).strip()
        publication_node = card.find(id=re.compile(r"fecPublicacionLabel$")) if card else None
        publication_date = _iso_dmy(publication_node.get_text(" ", strip=True) if publication_node else None)
        expediente = None
        if card:
            for strong in card.find_all("strong"):
                if "número de expediente" in strong.get_text(" ", strip=True).lower():
                    expediente = strong.next_sibling
                    while expediente and not getattr(expediente, "strip", None):
                        expediente = expediente.next_sibling
                    expediente = str(expediente).strip() if expediente else None
                    break
        # Preserve the original published type and issuer where shown.
        issuer = next((x.get_text(" ", strip=True) for x in card.select('a[title="Filtrar por entidad"]') if x.get_text(" ", strip=True)), None) if card else None
        rec: dict[str, Any] = {
            "id": "el-pinar-transparencia-" + hashlib.sha256(document_id.encode()).hexdigest()[:20],
            "fuente": "portal_transparencia_el_pinar",
            "fuente_original": "portal_transparencia_el_pinar",
            "documento_id": document_id,
            "url": urljoin(page_url, detail_path),
            "url_tablero": page_url,
            "titulo": title,
            "fecha_publicacion": publication_date,
            "descripcion": description or card_text,
        }
        if date_match:
            rec["fecha_documento"] = _iso_compact(date_match.group(1))
        if issuer:
            rec["procedencia"] = issuer
        if expediente:
            rec["expediente"] = expediente
        records.append(rec)

    next_target = None
    for link in soup.select('a[href*="dataPager"]'):
        href = html.unescape(link.get("href", ""))
        # The single-right arrow is the next page; the double-right arrow jumps
        # to the end and would skip intervening pages.
        if "dataPager$ctl02$ctl00" in href or "dataPager$ctl02$ctl00" in href.replace("\\$", "$"):
            match = _EVENT.search(href)
            if match:
                next_target = match.group(1)
                break
    return records, next_target


def parse_ordinances_page(page: str, page_url: str = ORDINANCES_URL) -> tuple[list[dict[str, Any]], str | None, bool]:
    """Parse the separate official ordinances/bandos/regulations catalogue."""
    soup = BeautifulSoup(page, "html.parser")
    text = soup.get_text(" ", strip=True)
    records: list[dict[str, Any]] = []
    for link in soup.select('a[id$="descripcionLinkButton"]'):
        href = html.unescape(link.get("href", ""))
        path_match = re.search(r'"(/publico/[^"\']+)"', href)
        if not path_match:
            continue
        detail_path = path_match.group(1)
        card = link.find_parent("div", class_="image-box") or link.parent
        description_node = card.select_one("p.margin-clear") if card else None
        title = description_node.get_text(" ", strip=True) if description_node else link.get_text(" ", strip=True)
        publication_node = card.find(id=re.compile(r"fecPublicacionLabel$")) if card else None
        category_node = card.find(id=re.compile(r"categoriaLabel$")) if card else None
        procedure_node = card.find(id=re.compile(r"procedimientoLabel$")) if card else None
        document_id = detail_path.rstrip("/").split("/")[-1]
        rec: dict[str, Any] = {
            "id": "el-pinar-ordenanzas-" + hashlib.sha256(document_id.encode()).hexdigest()[:20],
            "fuente": "portal_transparencia_ordenanzas",
            "fuente_original": "portal_transparencia_ordenanzas",
            "documento_id": document_id,
            "url": urljoin(page_url, detail_path),
            "url_tablero": page_url,
            "titulo": title,
        }
        if publication_node:
            published = _iso_dmy(publication_node.get_text(" ", strip=True))
            if published:
                rec["fecha_publicacion"] = published
        if description_node:
            rec["descripcion"] = title
        if category_node and category_node.get_text(" ", strip=True):
            rec["categoria"] = category_node.get_text(" ", strip=True)
        if procedure_node and procedure_node.get_text(" ", strip=True):
            rec["procedimiento"] = procedure_node.get_text(" ", strip=True)
        records.append(rec)
    next_target = None
    for link in soup.select('a[href*="dataPager"]'):
        href = html.unescape(link.get("href", ""))
        if "dataPager$ctl02$ctl00" in href:
            match = _EVENT.search(href)
            if match:
                next_target = match.group(1)
                break
    explicitly_empty = "No existe ninguna publicación que cumpla con los datos del filtro" in text
    return records, next_target, explicitly_empty


def _postback_data(page: str, event_target: str, *, historic: bool = True) -> dict[str, str]:
    soup = BeautifulSoup(page, "html.parser")
    form = soup.find("form", id="aspnetForm") or soup.find("form")
    data: dict[str, str] = {}
    if form:
        for field in form.select('input[type="hidden"][name]'):
            data[field["name"]] = field.get("value", "")
        if historic:
            checkbox = form.find("input", id=re.compile("historicoCheckBox$"))
            if checkbox and checkbox.has_attr("name"):
                data[checkbox["name"]] = checkbox.get("value", "on")
    data["__EVENTTARGET"] = event_target
    data["__EVENTARGUMENT"] = ""
    return data


def read_anuncios(board_url: str, *, delay_s: float, insecure_ssl: bool) -> BoardResult:
    """Union the official current board and historic municipal lists."""
    with requests.Session() as session:
        session.headers.update({"User-Agent": "homes-municipio-el-pinar/1.0"})
        # Keep the shared Gestiona reader as the source of the live board pages.
        current = read_board(board_url, delay_s=delay_s, insecure_ssl=insecure_ssl)
        for row in current.anuncios:
            row.setdefault("fuente_original", row.get("fuente", "gestiona"))
            row["url_tablero"] = board_url
        rows: dict[str, dict[str, Any]] = {row["id"]: row for row in current.anuncios}
        truncated = current.truncated
        page_url = ARCHIVE_URL
        try:
            response = session.get(page_url, timeout=30)
            response.raise_for_status()
            page = response.text
            # The authority's old archive is explicitly reached through its
            # historic checkbox. This is a read-only public search postback.
            initial = BeautifulSoup(page, "html.parser")
            checkbox = initial.find("input", id=re.compile("historicoCheckBox$"))
            if checkbox:
                data = _postback_data(page, checkbox.get("name", ""))
                response = session.post(page_url, data=data, timeout=30)
                response.raise_for_status()
                page = response.text
            visited: set[frozenset[str]] = set()
            for _ in range(ARCHIVE_MAX_PAGES):
                batch, next_target = parse_archive_page(page, page_url)
                for row in batch:
                    rows.setdefault(row["id"], row)
                key = frozenset(row["id"] for row in batch)
                if not next_target:
                    break
                if not batch or key in visited:
                    truncated = True
                    break
                visited.add(key)
                data = _postback_data(page, next_target)
                response = session.post(page_url, data=data, timeout=30)
                response.raise_for_status()
                page = response.text
            else:
                truncated = True
        except (requests.RequestException, ValueError):
            truncated = True
        # A second, dedicated municipal publications catalogue lists ordinances,
        # bandos and regulations. It is not the independent procurement service.
        try:
            response = session.get(ORDINANCES_URL, timeout=30)
            response.raise_for_status()
            page = response.text
            visited: set[frozenset[str]] = set()
            for _ in range(ARCHIVE_MAX_PAGES):
                batch, next_target, explicitly_empty = parse_ordinances_page(page)
                for row in batch:
                    rows.setdefault(row["id"], row)
                if not batch and not explicitly_empty:
                    truncated = True
                    break
                key = frozenset(row["id"] for row in batch)
                if not next_target:
                    break
                if not batch or key in visited:
                    truncated = True
                    break
                visited.add(key)
                response = session.post(ORDINANCES_URL, data=_postback_data(page, next_target, historic=False), timeout=30)
                response.raise_for_status()
                page = response.text
            else:
                truncated = True
        except requests.RequestException:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()),
                           clicks=current.clicks, truncated=truncated)
