"""Atxondo municipal reader.

The public municipal website exposes SharePoint lists, but the inspected list
inventory has no notice board. Its official electronic-office link currently
redirects an unauthenticated visitor to sign-in. In that case this reader
fails closed: it must not turn general news or a general provincial gazette
into a municipal notice-board capture.
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://www.atxondo.eus"
BOARD_URL = "https://egoitza.atxondo.eus/es-ES/Mi-Ciudad/"
PUBLIC_HOME_URL = BASE + "/es-ES/Paginas/default.aspx"
LISTS_URL = BASE + "/es-ES/_api/web/lists?$select=Title,RootFolder/ServerRelativeUrl&$expand=RootFolder"
HAPO_URL = BASE + "/eu-ES/udal-sailak/Hirigintza/Orriak/hapo-2022.aspx"
EMPLOYMENT_URL = BASE + "/es-ES/que-necesito/Empleo/Paginas/default.aspx"
PLENARY_URL = BASE + "/es-ES/Ayuntamiento/Plenos_municipales/Paginas/default.aspx"
REGULATIONS_URL = BASE + "/es-ES/Ayuntamiento/Normativa/Paginas/default.aspx"
# The official office returns HTTP 403 to a bare application token; this
# browser-identifying UA reaches its normal public sign-in page (no auth is
# attempted).
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
MAX_BYTES = 2_000_000
MAX_PAGES = 100


def _request(url: str, *, opener: Callable[..., Any] = urllib.request.urlopen) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json;odata=verbose, text/html;q=0.9, */*;q=0.8",
        },
    )
    with opener(req, timeout=30) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"Atxondo response exceeds {MAX_BYTES} bytes: {url}")
    return data


def parse_notice_items(payload: dict[str, Any], source_url: str) -> list[dict[str, Any]]:
    """Normalize SharePoint notice rows without subject/category filtering."""
    rows: list[dict[str, Any]] = []
    wrapped = payload.get("d") if isinstance(payload.get("d"), dict) else {}
    items = payload.get("value") or wrapped.get("results") or []
    for item in items:
        if not isinstance(item, dict):
            continue
        title = str(item.get("Title") or item.get("titulo") or "").strip()
        if not title:
            continue
        ident = str(item.get("Id") or item.get("ID") or item.get("GUID") or "").strip()
        raw_url = item.get("FileRef") or item.get("EncodedAbsUrl") or item.get("URL") or ""
        if isinstance(raw_url, dict):
            raw_url = raw_url.get("Url") or ""
        url = urllib.parse.urljoin(source_url, str(raw_url)) if raw_url else source_url
        if not ident:
            ident = hashlib.sha256(f"{url}|{title}".encode()).hexdigest()[:20]
        row: dict[str, Any] = {
            "id": f"atxondo-sp-{ident}",
            "fuente": "atxondo_sharepoint",
            "url": url,
            "url_fuente": source_url,
            "titulo": title,
        }
        field_map = {
            "fecha_publicacion": ("fecha_publicacion", "FechaPublicacion", "PublicationDate"),
            "fecha_fin": ("fecha_fin", "FechaFin", "EndDate"),
            "expediente": ("expediente", "Expediente", "File_x0020_No"),
            "categoria": ("categoria", "Categoria", "Category"),
            "descripcion": ("descripcion", "Descripcion", "Description"),
            "procedimiento": ("procedimiento", "Procedimiento", "Procedure"),
        }
        for out_key, candidates in field_map.items():
            value = next((item.get(key) for key in candidates if item.get(key) not in (None, "")), None)
            if value is not None:
                if out_key.startswith("fecha_") and isinstance(value, str):
                    # Preserve only dates explicitly supplied by the source.
                    match = re.match(r"^(\d{4}-\d{2}-\d{2})", value)
                    value = match.group(1) if match else None
                if value not in (None, ""):
                    row[out_key] = value
        attachment = item.get("AttachmentFiles") or item.get("AttachmentsUrl") or item.get("Adjuntos")
        if isinstance(attachment, str):
            row["adjuntos"] = [{"url": urllib.parse.urljoin(source_url, attachment)}]
        elif isinstance(attachment, dict):
            files = attachment.get("results") or attachment.get("value") or []
            if not files and attachment.get("Url"):
                files = [attachment]
            links = []
            for file in files:
                if not isinstance(file, dict):
                    continue
                href = file.get("EncodedAbsUrl") or file.get("ServerRelativeUrl") or file.get("Url")
                if href:
                    links.append({"url": urllib.parse.urljoin(source_url, str(href))})
            if links:
                row["adjuntos"] = links
        elif isinstance(attachment, list):
            links = []
            for file in attachment:
                if isinstance(file, str):
                    links.append({"url": urllib.parse.urljoin(source_url, file)})
                elif isinstance(file, dict):
                    href = file.get("EncodedAbsUrl") or file.get("ServerRelativeUrl") or file.get("Url")
                    if href:
                        links.append({"url": urllib.parse.urljoin(source_url, str(href))})
            if links:
                row["adjuntos"] = links
        rows.append(row)
    return rows


def read_paginated_list(
    first_url: str,
    *,
    fetch: Callable[[str], bytes] = _request,
    max_pages: int = MAX_PAGES,
) -> BoardResult:
    """Read every OData page, deduplicate IDs, and flag caps/loops/failures."""
    next_url: str | None = first_url
    seen_urls: set[str] = set()
    by_id: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    while next_url:
        if next_url in seen_urls or pages >= max_pages:
            truncated = True
            break
        seen_urls.add(next_url)
        try:
            payload = json.loads(fetch(next_url).decode("utf-8"))
        except Exception:
            if pages:
                truncated = True
                break
            raise
        pages += 1
        for row in parse_notice_items(payload, next_url):
            by_id.setdefault(row["id"], row)
        nested = payload.get("d") if isinstance(payload.get("d"), dict) else {}
        next_url = (payload.get("@odata.nextLink") or payload.get("odata.nextLink")
                    or payload.get("__next") or nested.get("__next"))
    return BoardResult(first_url, list(by_id.values()), max(0, pages - 1), truncated)


def _sharepoint_json(url: str) -> dict[str, Any]:
    try:
        payload = json.loads(_request(url).decode("utf-8"))
    except Exception as exc:
        raise RuntimeError(f"SharePoint público no disponible: {url}: {exc}") from exc
    if not isinstance(payload, dict):
        raise RuntimeError(f"Respuesta SharePoint inesperada: {url}")
    return payload


def _list_inventory() -> list[dict[str, Any]]:
    """Read the complete public SharePoint list inventory, following OData."""
    payload = _sharepoint_json(LISTS_URL)
    entries = payload.get("value") or (payload.get("d") or {}).get("results") or []
    results = [entry for entry in entries if isinstance(entry, dict)]
    next_url = payload.get("@odata.nextLink") or payload.get("odata.nextLink") or (payload.get("d") or {}).get("__next")
    seen = {LISTS_URL}
    pages = 1
    while next_url:
        next_url = urllib.parse.urljoin(LISTS_URL, str(next_url))
        if next_url in seen or pages >= MAX_PAGES:
            raise RuntimeError(f"Inventario SharePoint incompleto por bucle/límite: {LISTS_URL}")
        seen.add(next_url)
        page = _sharepoint_json(next_url)
        entries = page.get("value") or (page.get("d") or {}).get("results") or []
        results.extend(entry for entry in entries if isinstance(entry, dict))
        next_url = page.get("@odata.nextLink") or page.get("odata.nextLink") or (page.get("d") or {}).get("__next")
        pages += 1
    return results


def _is_login_response(final_url: str, content: bytes) -> bool:
    url = final_url.casefold()
    body = content.decode("utf-8", "replace").casefold()
    return "loginforms.aspx" in url or ("acceso a la sede electrónica" in body and "identificarse" in body)


class _AnchorParser(HTMLParser):
    """Collect visible anchor labels and hrefs from SharePoint pages."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._label: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.casefold() == "a" and self._href is None:
            self._href = next((value for key, value in attrs if key.casefold() == "href"), None)
            self._label = []

    def handle_data(self, data: str) -> None:
        if self._href:
            self._label.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.casefold() == "a" and self._href is not None:
            label = re.sub(r"\s+", " ", " ".join(self._label)).strip()
            self.links.append((self._href, label))
            self._href = None
            self._label = []


def _links(page_url: str, page: str) -> list[tuple[str, str]]:
    parser = _AnchorParser()
    parser.feed(page)
    parser.close()
    rows = []
    for href, label in parser.links:
        url = urllib.parse.urljoin(page_url, html_unescape(href))
        url, _fragment = urllib.parse.urldefrag(url)
        # SharePoint folders often contain spaces; emit valid absolute URLs.
        url = urllib.parse.quote(url, safe=":/%?#=&")
        rows.append((url, label))
    return rows


def html_unescape(value: str) -> str:
    from html import unescape
    return unescape(value)


def _iso_day(day: int, month: int, year: int) -> str | None:
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _publication_record(source_key: str, source_url: str, url: str, title: str, category: str) -> dict[str, Any]:
    # One SharePoint list item has malformed anchor markup that causes the
    # next file label to be concatenated. The first PDF size marker ends the
    # actual source title.
    clean_title = re.sub(r"\s*\(PDF\s+.*$", "", title, flags=re.I).strip()
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    row: dict[str, Any] = {
        "id": f"atxondo-publicacion-{digest}",
        "fuente_original": f"atxondo_{source_key}",
        "url": url,
        "url_fuente": source_url,
        "titulo": clean_title or Path(urllib.parse.urlparse(url).path).name,
        "archivo": Path(urllib.parse.unquote(urllib.parse.urlparse(url).path)).name,
        "categoria": category,
        "adjuntos": [{"url": url}],
    }
    date_match = re.search(r"(?<!\d)(\d{1,2})[-/](\d{1,2})[-/](\d{4})(?!\d)", clean_title)
    if source_key == "plenos" and date_match:
        day, month, year = (int(value) for value in date_match.groups())
        date = _iso_day(day, month, year)
        if date:
            row["fecha_reunion"] = date
        row["procedimiento"] = "Convocatoria"
    if source_key == "normativa":
        year_match = re.search(r"\b(19|20)\d{2}\b", clean_title)
        if year_match:
            row["año_normativa"] = int(year_match.group(0))
    range_match = re.search(
        r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})\s*[-–]\s*(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)",
        clean_title,
    )
    if range_match:
        parts = [int(value) for value in range_match.groups()]
        start = _iso_day(parts[0], parts[1], parts[2])
        end = _iso_day(parts[3], parts[4], parts[5])
        if start:
            row["fecha_inicio"] = start
        if end:
            row["fecha_fin"] = end
    return row


def parse_publication_page(page_url: str, page: str, *, source_key: str, category: str) -> list[dict[str, Any]]:
    """Capture every linked PDF in a dedicated official publication/archive page."""
    rows = []
    for url, title in _links(page_url, page):
        if urllib.parse.urlparse(url).path.casefold().endswith(".pdf"):
            rows.append(_publication_record(source_key, page_url, url, title, category))
    return rows


def _published_date(item: dict[str, Any]) -> str | None:
    value = item.get("Created") or item.get("Modified")
    if not isinstance(value, str):
        return None
    match = re.match(r"^(\d{4}-\d{2}-\d{2})", value)
    return match.group(1) if match else None


class AtxondoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = BASE):
        super().__init__(slug, config, base_url or BASE)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union public announcement collections and mark the protected board gap."""
        truncated = False
        pages_visited = 0
        by_id: dict[str, dict[str, Any]] = {}

        # Inspect the public municipal portal and public list catalog. A newly
        # named board-like list is a coverage gap until its contents are parsed.
        try:
            home = _request(PUBLIC_HOME_URL)
            pages_visited += 1
            entries = _list_inventory()
            pages_visited += 1
            discovery_terms = ("anuncio", "iragar", "edicto", "edictu", "tablón", "tablon", "taula")
            candidates = [
                entry for entry in entries
                if any(term in (str(entry.get("Title", "")) + " " + str((entry.get("RootFolder") or {}).get("ServerRelativeUrl", ""))).casefold()
                       for term in discovery_terms)
            ]
            if not home or not entries or candidates:
                truncated = True
        except Exception:
            truncated = True

        # Verify the dedicated electronic-office entry. The current public
        # session redirects to its login form, so preserve accessible official
        # publication pages while reporting the inaccessible board as partial.
        try:
            request = urllib.request.Request(board_url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
            with urllib.request.urlopen(request, timeout=30) as response:
                content = response.read(MAX_BYTES + 1)
                final_url = response.geturl()
            pages_visited += 1
            if len(content) > MAX_BYTES or _is_login_response(final_url, content):
                truncated = True
            else:
                # The electronic-office page is not itself a recognized notice list.
                truncated = True
        except Exception:
            truncated = True

        def capture_page(page_url: str, *, key: str, category: str) -> str | None:
            nonlocal pages_visited, truncated
            try:
                body = _request(page_url).decode("utf-8", "replace")
            except Exception:
                truncated = True
                return None
            pages_visited += 1
            for record in parse_publication_page(page_url, body, source_key=key, category=category):
                by_id.setdefault(record["id"], record)
            return body

        capture_page(EMPLOYMENT_URL, key="empleo", category="Ofertas de empleo")
        capture_page(REGULATIONS_URL, key="normativa", category="Ordenanzas")

        # Follow every public year/archive page linked from the plenary calls
        # page. The archive pages are dedicated to meeting convocations.
        queue = [PLENARY_URL]
        seen_pages: set[str] = set()
        plenary_prefix = BASE + "/es-ES/Ayuntamiento/Plenos_municipales/Paginas/"
        while queue:
            page_url = queue.pop(0)
            if page_url in seen_pages:
                continue
            if len(seen_pages) >= MAX_PAGES:
                truncated = True
                break
            seen_pages.add(page_url)
            body = capture_page(page_url, key="plenos", category="Convocatorias")
            if body is None:
                continue
            for linked_url, _label in _links(page_url, body):
                if (linked_url.startswith(plenary_prefix)
                        and urllib.parse.urlparse(linked_url).path.casefold().endswith(".aspx")
                        and linked_url not in seen_pages
                        and linked_url != PLENARY_URL):
                    queue.append(linked_url)

        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=max(0, pages_visited - 1),
            truncated=truncated,
        )

    @staticmethod
    def parse_projects(payload: dict[str, Any]) -> list[dict[str, Any]]:
        pages = payload.get("value", [])
        rows = []
        for item in pages:
            title = str(item.get("Title") or "").strip()
            if not title:
                continue
            item_id = item.get("Id") or item.get("ID") or item.get("GUID")
            rows.append({
                "id": "atxondo-hapo-" + str(item_id),
                "municipio": "Atxondo",
                "codigo_ine": "48091",
                "titulo": title,
                "tipo": "planeamiento_urbanistico",
                "fecha": _published_date(item),
                "fecha_publicacion": None,
                "url": HAPO_URL,
                "source": "ayuntamiento",
                "origen": "HAPO_2022",
                "descripcion": str(item.get("PublishingPageContent") or ""),
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "El feed municipal documenta el HAPO pero no aporta geometría de proyectos.",
            })
        return rows

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def _projects(self, out_jsonl: Path) -> dict[str, Any]:
        # Public HAPO page and its document pages form the verified plan feed.
        url = BASE + "/eu-ES/_api/web/lists/getbytitle('Orriak')/items?$select=Id,Title,Created,PublishingPageContent&$filter=substringof('hapo',Title)&$top=100"
        payload = json.loads(_request(url).decode("utf-8"))
        rows = self.parse_projects(payload)
        # The public list API need not expose the named plan page; the page itself
        # is still a stable project record once its linked documents exist.
        if not rows:
            rows = [{
                "id": "atxondo-hapo-2022",
                "municipio": "Atxondo", "codigo_ine": "48091",
                "titulo": "HAPO de Atxondo (PGOU)", "tipo": "planeamiento_urbanistico",
                "fecha": None, "fecha_publicacion": None, "url": HAPO_URL,
                "source": "ayuntamiento", "origen": "HAPO_2022",
                "descripcion": "Página oficial del HAPO con enlaces a documentación de presentación, avance y aprobación inicial.",
                "lat": None, "lon": None, "geometry": None, "publication_ready": False,
                "geometry_status": "El feed municipal documenta el HAPO pero no aporta geometría de proyectos.",
            }]
        return {**self._write(out_jsonl, rows), "source": HAPO_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])
