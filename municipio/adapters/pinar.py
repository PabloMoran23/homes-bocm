"""Lectura pública del tablón G·TABLÓN y del archivo municipal de Píñar."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://moad.dipgra.es/moad/Gtablon_web-moad/index.htm?codOrganismo=TA159"
ARCHIVE_URL = "https://pinar.es/participacion/anuncios/"
PLANNING_URL = "https://pinar.es/ayuntamiento/plan-de-ordenacion-urbana/"
USER_AGENT = "homes-municipio-pinar/1.0 (public municipal notice capture)"
DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso(value: str) -> str | None:
    match = DATE.search(value or "")
    if not match:
        return None
    try:
        day, month, year = (int(part) for part in match.groups())
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _id(source: str, identity: str) -> str:
    digest = hashlib.sha256(f"{source}|{identity}".encode()).hexdigest()[:24]
    return f"pinar-{source}-{digest}"


def parse_moad_page(page: str, page_url: str = BOARD_URL) -> list[dict]:
    """Parse one publicly rendered G·TABLÓN page without subject filtering."""
    soup = BeautifulSoup(page, "html.parser")
    result = []
    for row in soup.select("tr.rich-table-row"):
        text = row.get_text(" ", strip=True)
        number_match = re.search(r"N\s*[.º°]*\s*(\d{4}/\d+)", text, re.I)
        title_link = row.select_one("a[id$=':j_id116']") or row.select_one("b a")
        title = title_link.get_text(" ", strip=True) if title_link else ""
        if not title:
            continue
        published_match = re.search(r"Publicado el\s+(\d{1,2}/\d{1,2}/\d{4})(?:\s+(\d{2}:\d{2}:\d{2}))?", text, re.I)
        end_match = re.search(r"Fecha fin el\s+(\d{1,2}/\d{1,2}/\d{4})(?:\s+(\d{2}:\d{2}:\d{2}))?", text, re.I)
        number = number_match.group(1) if number_match else ""
        detail = row.select_one("a[title='Consultar Anuncio']")
        result.append({
            "id": _id("moad", number or f"{title}|{published_match.group(0) if published_match else ''}"),
            "fuente": "moad_tablon_pinar",
            "sede": "moad.dipgra.es",
            "documento_id": number or None,
            "url": page_url,
            "titulo": title,
            "fecha_publicacion": _iso(published_match.group(1)) if published_match else None,
            "fecha_fin": _iso(end_match.group(1)) if end_match else None,
            "descripcion": title,
            "categoria": None,
            "procedimiento": None,
            "expediente": number or None,
            "adjuntos": [],
            "detalle_disponible": bool(detail),
        })
    return result


def parse_archive_page(page: str, page_url: str = ARCHIVE_URL) -> tuple[list[dict], str | None]:
    """Parse the municipal website's published notice archive and next page."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    for card in soup.select(".listado-noticias li, article, .item, .noticia"):
        link = card.select_one("a[href]")
        if not link:
            continue
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if parsed.hostname != "pinar.es" or "/participacion/anuncios/" not in parsed.path or parsed.path.rstrip("/") == "/participacion/anuncios":
            continue
        title = link.get_text(" ", strip=True)
        if not title or title.lower() == "ir al detalle":
            heading = card.select_one("h1, h2, h3, h4")
            title = heading.get_text(" ", strip=True) if heading else ""
        if not title or title.lower() == "ir al detalle":
            heading = link.find_next(["h2", "h3", "h4"])
            title = heading.get_text(" ", strip=True) if heading else ""
        if not title:
            continue
        text = card.get_text(" ", strip=True)
        published = re.search(r"\b\d{1,2}\s+[a-záéíóú]+\s+\d{4}\b", text, re.I)
        details = parse_archive_detail(target, title, text, page_url)
        records[target] = details
    # Site's listing uses a date/title/"Ir al detalle" sequence rather than cards.
    if not records:
        for link in soup.select("a[href]"):
            target = urljoin(page_url, link["href"])
            if urlparse(target).hostname != "pinar.es" or not re.match(r"/participacion/anuncios/.+", urlparse(target).path):
                continue
            title_node = link.find_parent().find_next(["h2", "h3", "h4"])
            title = title_node.get_text(" ", strip=True) if title_node else ""
            if not title:
                continue
            card = link.find_parent()
            while card and not re.search(r"\d{1,2}\s+[a-záéíóú]+\s+\d{4}", card.get_text(" ", strip=True), re.I):
                card = card.parent
            records[target] = parse_archive_detail(target, title, card.get_text(" ", strip=True) if card else "", page_url)
    next_link = soup.select_one("a[rel='next'][href], .pagination a.next[href], a.next[href]")
    return list(records.values()), urljoin(page_url, next_link["href"]) if next_link else None


def parse_archive_detail(url: str, title: str, listing_text: str, listing_url: str) -> dict:
    match = re.search(r"\b(\d{1,2})\s+([a-záéíóú]+)\s+(\d{4})\b", listing_text, re.I)
    month_names = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
                   "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
    published = None
    if match and match.group(2).lower() in month_names:
        try:
            published = datetime(int(match.group(3)), month_names[match.group(2).lower()], int(match.group(1))).date().isoformat()
        except ValueError:
            pass
    return {"id": _id("web", url), "fuente": "web_municipal_pinar", "sede": "pinar.es",
            "documento_id": None, "url": url, "titulo": title, "fecha_publicacion": published,
            "fecha_fin": None, "descripcion": None, "categoria": None, "procedimiento": None,
            "expediente": None, "adjuntos": [], "listado_url": listing_url}


class PinarAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union deduplicada del G·TABLÓN oficial y el archivo de anuncios web."""
        rows: dict[str, dict] = {}
        pages = 0
        truncated = False
        visited: set[tuple[str, str]] = set()
        try:
            response = self.session.get(board_url, timeout=40)
            response.raise_for_status()
            effective_board = response.url
            if "G·TABLÓN" not in response.text and "G&middot;TABL" not in response.text and "idBandejaAnuncios" not in response.text:
                raise ValueError(f"La respuesta no parece G·TABLÓN: {effective_board}")
            body = response.text
            # The public search form explicitly offers "¿Mostrar históricos?".
            # Enable it before paging so expired publications are captured too.
            expanded = _ajax_post(self.session, effective_board, body, "j_id33", "j_id33:j_id35")
            if expanded is not None:
                body = expanded
                historical = _ajax_post(self.session, effective_board, body, "idBandejaAnuncios",
                                        "idBandejaAnuncios:j_id94", extra={"idBandejaAnuncios:j_id89": "on"})
                if historical is not None:
                    body = historical
            while effective_board:
                if pages >= 100:
                    truncated = True
                    break
                page_key = (effective_board, hashlib.sha256(body.encode()).hexdigest())
                if page_key in visited:
                    truncated = True
                    break
                visited.add(page_key)
                pages += 1
                for record in parse_moad_page(body, board_url):
                    rows.setdefault(record["id"], record)
                if not rows and not re.search(r"no hay (?:ning[uú]n )?(?:anuncio|registro)|no se han encontrado elementos", body, re.I):
                    raise ValueError(f"G·TABLÓN no confirma bandeja vacía: {effective_board}")
                next_page = _next_moad_page(body)
                if not next_page:
                    break
                response = self.session.post(effective_board, data=next_page, timeout=40,
                                             headers={"Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest",
                                                      "Referer": effective_board})
                response.raise_for_status()
                body = response.text
                if "<partial-response" in body and "<error" in body:
                    truncated = True
                    break
                if "idBandejaAnuncios" not in body and "partial-response" not in body:
                    truncated = True
                    break
                effective_board = response.url
            else:
                truncated = True
        except Exception:
            raise

        archive_url = ARCHIVE_URL
        archive_seen: set[str] = set()
        archive_pages = 0
        while archive_url and archive_url not in archive_seen and archive_pages < 50:
            archive_seen.add(archive_url)
            archive_pages += 1
            try:
                response = self.session.get(archive_url, timeout=40)
                response.raise_for_status()
                found, next_url = parse_archive_page(response.text, response.url)
                if not found and archive_pages == 1:
                    raise ValueError(f"El archivo municipal no devolvió anuncios: {response.url}")
                for record in found:
                    # Detail pages disclose exact dates and attachment URLs.
                    try:
                        detail_response = self.session.get(record["url"], timeout=30)
                        detail_response.raise_for_status()
                        detail = BeautifulSoup(detail_response.text, "html.parser")
                        main = detail.select_one("main, article, .contenido, .content") or detail
                        record["descripcion"] = main.get_text(" ", strip=True)[:4000]
                        for link in main.select("a[href]"):
                            target = urljoin(detail_response.url, link["href"])
                            if urlparse(target).hostname == "pinar.es" and re.search(r"\.(pdf|docx?|odt|xlsx?)(?:$|\?)", urlparse(target).path, re.I):
                                record["adjuntos"].append({"titulo": link.get_text(" ", strip=True) or "Documento", "url": target})
                        date_text = main.get_text(" ", strip=True)
                        named = re.search(r"\b(lunes|martes|miércoles|jueves|viernes|sábado|domingo)\s+(\d{1,2})\s+de\s+([a-záéíóú]+)\s+(\d{4})\b", date_text, re.I)
                        if named:
                            month = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}.get(named.group(3).lower())
                            if month:
                                record["fecha_publicacion"] = datetime(int(named.group(4)), month, int(named.group(2))).date().isoformat()
                    except Exception:
                        truncated = True
                    rows.setdefault(record["id"], record)
                archive_url = next_url
            except Exception:
                truncated = True
                break
        if archive_url and archive_pages >= 50:
            truncated = True
        if archive_url in archive_seen:
            truncated = True
        notices = _deduplicate(list(rows.values()))
        return BoardResult(board_url=board_url, anuncios=notices, clicks=max(0, pages + archive_pages - 2), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        # Official planning page documents the PBOM advance and its public records.
        row = {"id": _id("planning", PLANNING_URL), "municipio": "Píñar", "codigo_ine": "18159",
               "titulo": "Avance del Plan Básico de Ordenación Municipal (PBOM)",
               "descripcion": "La página municipal informa de las memorias del Avance PBOM y remite a Transparencia de la sede electrónica; planos disponibles en consulta municipal.",
               "url": PLANNING_URL, "inventory_url": PLANNING_URL, "source": "ayuntamiento",
               "origen": "planeamiento_municipal", "publication_ready": False, "geometry_status": "unavailable"}
        output = Path(out_jsonl); output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"count": 1, "written": 1, "publication_ready": False, "coverage": "official_planning_page"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True); Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público de licencias municipales"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)


def _next_moad_page(page: str) -> dict[str, str] | None:
    """Find a rendered RichFaces data-scroller page and build its JSF postback."""
    soup = BeautifulSoup(page, "html.parser")
    pager = soup.select_one(".rich-datascr")
    if not pager or "display:none" in (pager.get("style") or "").replace(" ", ""):
        return None
    pages = []
    for link in pager.select("a, input, td.rich-datascr-inact"):
        text = link.get_text(" ", strip=True) or link.get("value", "")
        data_page = link.get("data-page")
        if not data_page:
            onclick = link.get("onclick", "")
            match = re.search(r"['\"]page['\"]\s*:\s*['\"]?(\d+)", onclick)
            data_page = match.group(1) if match else None
        target = int(data_page) if data_page and data_page.isdigit() else int(text) if text.isdigit() else None
        if target is not None:
            pages.append(target)
    if not pages:
        return None
    current = 1
    current_node = pager.select_one(".rich-datascr-act, .rich-datascr-current, [aria-current='page']")
    if current_node and current_node.get_text(" ", strip=True).isdigit():
        current = int(current_node.get_text(" ", strip=True))
    for node in pager.select("span, td"):  # RichFaces marks current page without a link.
        text = node.get_text(" ", strip=True)
        if text.isdigit() and ("rich-datascr-act" in " ".join(node.get("class", [])) or current_node is node):
            current = int(text)
    following = next((p for p in pages if p > current), None)
    if following is None:
        return None
    view_state = soup.select_one("input[name='javax.faces.ViewState']")
    state = view_state.get("value", "") if view_state else ""
    component = "idBandejaAnuncios:j_id104:ds"
    return {"idBandejaAnuncios": "idBandejaAnuncios", component: str(following),
            "AJAXREQUEST": "_viewRoot", "javax.faces.ViewState": state, "AJAX:EVENTS_COUNT": "1"}


def _ajax_post(session, url: str, page: str, form_id: str, event_id: str,
               extra: dict[str, str] | None = None) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    form = soup.find(id=form_id)
    if not form:
        return None
    payload = {field.get("name"): field.get("value", "")
               for field in form.select("input[type=hidden]") if field.get("name")}
    payload.update(extra or {})
    payload.update({"AJAXREQUEST": "_viewRoot", event_id: event_id, "AJAX:EVENTS_COUNT": "1"})
    response = session.post(url, data=payload, timeout=40,
                            headers={"Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest", "Referer": url})
    response.raise_for_status()
    return response.text


def _deduplicate(records: list[dict]) -> list[dict]:
    """Merge mirrored municipal-site notices with their MOAD board records."""
    output: list[dict] = []
    by_title: dict[str, int] = {}
    for record in records:
        title = unicodedata.normalize("NFKD", record.get("titulo", "")).encode("ascii", "ignore").decode().casefold()
        title = re.sub(r"[^a-z0-9]+", " ", title).strip()
        existing_index = by_title.get(title) if title else None
        if existing_index is not None:
            existing = output[existing_index]
            old_date, new_date = existing.get("fecha_publicacion"), record.get("fecha_publicacion")
            same_issue = not old_date or not new_date or abs((datetime.fromisoformat(old_date) - datetime.fromisoformat(new_date)).days) <= 7
            if same_issue and {existing.get("sede"), record.get("sede")} == {"moad.dipgra.es", "pinar.es"}:
                existing["mirror_urls"] = sorted(set(existing.get("mirror_urls", []) + [record["url"]]))
                existing.setdefault("mirror_dates", []).append({"url": record["url"], "fecha_publicacion": new_date})
                existing["adjuntos"] = existing.get("adjuntos", []) + [item for item in record.get("adjuntos", []) if item not in existing.get("adjuntos", [])]
                if not existing.get("descripcion") and record.get("descripcion"):
                    existing["descripcion"] = record["descripcion"]
                continue
        by_title[title] = len(output)
        output.append(record)
    return output
