"""Public Marcilla notice board (Sedipualba) and municipal planning page."""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://marcilla.sedipualba.es/tablondeanuncios/"
ARCHIVE = BOARD + "default.aspx?pub=false"
PLANNING = "https://www.marcilla.es/plan-especial-de-desarrollo-y-ordenacion-de-las-huertas-de-ocio-tradicionales/"
_DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_ROWS = re.compile(r'<tr\b[^>]*>\s*.*?anuncio\.aspx\?id=(\d+).*?</tr>', re.I | re.S)
_TITLE_ID = re.compile(r'<img[^>]+alt="([^"]*)"', re.I | re.S)
_SPAN_DATE = re.compile(r'<span[^>]*>(.*?)</span>', re.I | re.S)
_LINK = re.compile(r'<a\b[^>]*href="([^"]*anuncio\.aspx\?id=\d+[^"]*)"', re.I)
_TAG = re.compile(r"<[^>]+>")


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(_TAG.sub(" ", value))).strip()


def _date(value: str) -> str | None:
    match = _DATE.search(value)
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_list_page(page: str, source_url: str) -> tuple[list[dict[str, Any]], int]:
    """Return all notices in one Sedipualba results page and its page count."""
    records: list[dict[str, Any]] = []
    for row in _ROWS.finditer(page):
        fragment = row.group(0)
        code = row.group(1)
        link = _LINK.search(fragment)
        title_match = _TITLE_ID.search(fragment)
        date_match = _SPAN_DATE.search(fragment)
        title = _clean(title_match.group(1)) if title_match else ""
        if not title:
            # The title is the table cell following the date span on live pages.
            cells = re.findall(r"<td\b[^>]*>(.*?)</td>", fragment, re.I | re.S)
            title = _clean(cells[-1]) if cells else ""
        dates = _DATE.findall(html.unescape(date_match.group(1))) if date_match else []
        published = _date("/".join(dates[0])) if dates else None
        end = _date("/".join(dates[1])) if len(dates) > 1 else None
        detail_url = urljoin(source_url, html.unescape(link.group(1))) if link else urljoin(source_url, f"anuncio.aspx?id={code}")
        records.append({
            "id": "marcilla-sedipualba-" + code,
            "fuente": "sedipualba_marcilla",
            "sede": "marcilla.sedipualba.es",
            "documento_id": code,
            "expediente": code,
            "titulo": title,
            "url": detail_url,
            "fecha_publicacion": published,
            "fecha_fin": end,
        })
    page_count = 1
    pager = re.search(r'<select[^>]+ddlPaginaAnuncios[^>]*>(.*?)</select>', page, re.I | re.S)
    if pager:
        values = re.findall(r'<option\b[^>]*value="(\d+)"', pager.group(1), re.I)
        if values:
            page_count = max(int(value) for value in values) + 1
    return records, page_count


def parse_detail(page: str, record: dict[str, Any]) -> dict[str, Any]:
    """Add only explicit text, date, and downloadable-link metadata from a detail page."""
    out = dict(record)
    heading = re.search(r'<div id="leer"[^>]*>.*?<h2[^>]*>(.*?)</h2>', page, re.I | re.S)
    if heading:
        out["titulo"] = _clean(heading.group(1)) or out.get("titulo")
    code = re.search(r"Código de anuncio:\s*(\d+)", _clean(page), re.I)
    if code:
        out["expediente"] = code.group(1)
    description = re.search(r'<div style="padding:\s*10px[^>]*>(.*?)</div>', page, re.I | re.S)
    if description:
        text = _clean(description.group(1))
        if text:
            out["descripcion"] = text
    exposure = re.search(r'class="fechas-exposicion"[^>]*>(.*?)</div>', page, re.I | re.S)
    if exposure:
        dates = _DATE.findall(html.unescape(exposure.group(1)))
        if dates and not out.get("fecha_publicacion"):
            out["fecha_publicacion"] = _date("/".join(dates[0]))
    attachments = []
    for match in re.finditer(
        r'class="adjunto-titulo"[^>]*>(.*?)</div>.*?<a\b'
        r'(?:[^>]*href="([^"]+)"[^>]*class="adjunto-descargar[^"]*"|'
        r'[^>]*class="adjunto-descargar[^"]*"[^>]*href="([^"]+)")',
        page, re.I | re.S,
    ):
        url = match.group(2) or match.group(3)
        attachments.append({"titulo": _clean(match.group(1)), "url": urljoin(BOARD, html.unescape(url))})
    if attachments:
        out["adjuntos"] = attachments
    return out


class _FormParser(HTMLParser):
    """Extract WebForms fields and the number of available archive pages."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.fields: dict[str, str] = {}
        self.current_select: tuple[str, str | None] | None = None
        self.page_values: list[int] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        if tag == "input" and attrs.get("name"):
            self.fields[str(attrs["name"])] = str(attrs.get("value") or "")
        elif tag == "select" and attrs.get("name"):
            self.current_select = (str(attrs["name"]), attrs.get("id"))
        elif tag == "option" and self.current_select and "ddlPaginaAnuncios" in (self.current_select[0] + str(self.current_select[1])):
            value = attrs.get("value")
            if value is not None and str(value).isdigit():
                self.page_values.append(int(str(value)))

    def handle_endtag(self, tag: str) -> None:
        if tag == "select":
            self.current_select = None


def form_payload(page: str, page_index: int) -> tuple[dict[str, str], int]:
    parser = _FormParser()
    parser.feed(page)
    if not parser.page_values:
        return {}, 1
    fields = {key: value for key, value in parser.fields.items() if key.startswith("__")}
    fields.update({
        "__EVENTTARGET": "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios",
        "__EVENTARGUMENT": "",
        "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios": str(page_index),
    })
    return fields, max(parser.page_values) + 1


def _area_options(page: str) -> list[tuple[str, str]]:
    match = re.search(r'<select[^>]+ddlArea[^>]*>(.*?)</select>', page, re.I | re.S)
    if not match:
        return []
    return [(value, _clean(label)) for value, label in re.findall(
        r'<option\b[^>]*value="([^"]*)"[^>]*>(.*?)</option>', match.group(1), re.I | re.S
    ) if value]


def _postback_payload(page: str, event_target: str, field: str, value: str) -> dict[str, str]:
    parser = _FormParser()
    parser.feed(page)
    payload = {key: val for key, val in parser.fields.items() if key.startswith("__")}
    payload.update({"__EVENTTARGET": event_target, "__EVENTARGUMENT": "", field: value})
    return payload


class MarcillaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "", fetcher: Callable[..., bytes] | None = None):
        super().__init__(slug, config, base_url or "https://www.marcilla.es")
        self.fetcher = fetcher or self._fetch
        self.last_capture: dict[str, Any] = {}

    def _fetch(self, url: str, data: bytes | None = None) -> bytes:
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-marcilla/1.0")}
        if data is not None:
            headers.update({"Content-Type": "application/x-www-form-urlencoded", "Referer": ARCHIVE})
        with urlopen(Request(url, data=data, headers=headers), timeout=40) as response:
            body = response.read(4_000_001)
            if len(body) > 4_000_000:
                raise ValueError(f"Oversized response: {url}")
            return body

    @staticmethod
    def _decode(body: bytes) -> str:
        return body.decode("utf-8", errors="replace")

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: dict[str, dict[str, Any]] = {}
        pages_visited: list[str] = []
        initial_pages: dict[str, str] = {}
        truncated = False
        # Current notices and the Sedipualba public retired-notice archive.
        for list_url, archived in ((board_url, False), (urljoin(board_url, "default.aspx?pub=false"), True)):
            try:
                page = self._decode(self.fetcher(list_url))
                if "Tablón de anuncios" not in _clean(page) and "Anuncios publicados" not in _clean(page):
                    raise ValueError(f"Response is not a notice board: {list_url}")
                initial_pages[list_url] = page
                records, page_count = parse_list_page(page, list_url)
                pages_visited.append(list_url)
                if not records and "Histórico de anuncios retirados" not in _clean(page):
                    raise ValueError(f"No verifiable notices or empty-board confirmation: {list_url}")
                for record in records:
                    rows.setdefault(record["id"], record)
                if archived and page_count > 1000:
                    page_count, truncated = 1000, True
                for page_index in range(1, page_count):
                    fields, _ = form_payload(page, page_index)
                    if not fields:
                        truncated = True
                        break
                    from urllib.parse import urlencode
                    try:
                        page = self._decode(self.fetcher(list_url, urlencode(fields).encode("utf-8")))
                    except Exception:
                        truncated = True
                        break
                    records, _ = parse_list_page(page, list_url)
                    pages_visited.append(list_url + f"#pagina={page_index + 1}")
                    if not records:
                        truncated = True
                        break
                    for record in records:
                        rows.setdefault(record["id"], record)
            except Exception:
                truncated = True

        # Sedipualba does not show the assigned area on a notice row. Its official
        # area filter is the only public per-notice category source, so visit each
        # exposed area on both the live board and retired archive.
        categories = _area_options(next(iter(initial_pages.values()), ""))
        for list_url, initial_page in initial_pages.items():
            for area_id, area_name in categories:
                try:
                    payload = _postback_payload(
                        initial_page,
                        "ctl00$ctl00$cphM$cph$btnBuscar",
                        "ctl00$ctl00$cphM$cph$ddlArea",
                        area_id,
                    )
                    from urllib.parse import urlencode
                    category_page = self._decode(self.fetcher(list_url, urlencode(payload).encode("utf-8")))
                    category_rows, page_count = parse_list_page(category_page, list_url)
                    pages_visited.append(list_url + f"#area={area_id}&pagina=1")
                    for row in category_rows:
                        if row["id"] in rows:
                            rows[row["id"]]["categoria"] = area_name
                    for page_index in range(1, page_count):
                        payload, _ = form_payload(category_page, page_index)
                        if not payload:
                            truncated = True
                            break
                        payload["ctl00$ctl00$cphM$cph$ddlArea"] = area_id
                        category_page = self._decode(self.fetcher(list_url, urlencode(payload).encode("utf-8")))
                        category_rows, _ = parse_list_page(category_page, list_url)
                        pages_visited.append(list_url + f"#area={area_id}&pagina={page_index + 1}")
                        if not category_rows:
                            truncated = True
                            break
                        for row in category_rows:
                            if row["id"] in rows:
                                rows[row["id"]]["categoria"] = area_name
                except Exception:
                    truncated = True
        if not rows:
            return BoardResult(board_url=board_url, anuncios=[], clicks=max(0, len(pages_visited) - 2), truncated=True)

        # Fetch details for each public notice to preserve description and attachments.
        detailed: list[dict[str, Any]] = []
        for row in rows.values():
            try:
                detail = self._decode(self.fetcher(row["url"]))
                detailed.append(parse_detail(detail, row))
                pages_visited.append(row["url"])
            except Exception:
                detailed.append(row)
                truncated = True
        list_pages = sum("#pagina=" in item or "#area=" in item for item in pages_visited) + len(initial_pages)
        self.last_capture = {"pages_visited": pages_visited, "notice_rows": len(detailed), "list_pages": list_pages}
        return BoardResult(board_url=board_url, anuncios=detailed, clicks=max(0, list_pages - len(initial_pages)), truncated=truncated)

    @staticmethod
    def parse_projects(page: str) -> list[dict[str, Any]]:
        title = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.I | re.S)
        if not title:
            title = next((match for match in re.finditer(r"<h2[^>]*>(.*?)</h2>", page, re.I | re.S)
                          if "plan especial" in _clean(match.group(1)).lower()), None)
        links = re.findall(r'<a\b[^>]*href="([^"]+\.pdf(?:\?[^"]*)?)"[^>]*>(.*?)</a>', page, re.I | re.S)
        if not title or "huertas de ocio" not in _clean(title.group(1)).lower() or not links:
            raise ValueError("Municipal planning page does not expose the verified Plan Especial documents")
        documents = [{"titulo": _clean(label), "url": urljoin(PLANNING, html.unescape(url))} for url, label in links]
        identifier = hashlib.sha256(PLANNING.encode()).hexdigest()[:16]
        text = _clean(re.sub(r"<script\b.*?</script>|<style\b.*?</style>", " ", page, flags=re.I | re.S))
        return [{
            "id": "marcilla-proyecto-" + identifier,
            "municipio": "Marcilla", "codigo_ine": "31163",
            "titulo": _clean(title.group(1)), "tipo": "Plan Especial",
            "fase": None, "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
            "url": PLANNING, "url_documento": documents[0]["url"],
            "documentos": documents, "descripcion": text[:4000],
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "No verified project geometry available from the municipal source",
            "source": "ayuntamiento", "origen": "planeamiento_municipal",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self.parse_projects(self._decode(self.fetcher(PLANNING)))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence feed"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
