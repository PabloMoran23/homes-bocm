"""Public notice board reader for Ricote's eXperta PAEMUR portal."""
from __future__ import annotations

import ast
import hashlib
import html
import json
import re
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.ricote.regiondemurcia.es/web/tablonEdictos.do?opcion=0&entidad=30034&idioma=1"
ROOT = "https://sede.ricote.regiondemurcia.es"
USER_AGENT = "homes-municipio-ricote/1.0"
PLANNING_SOURCE = "https://sitmurcia.carm.es/planeamiento-urbanistico"
PLANNING_STATUS = "https://www.carm.es/web/servlet/descarga?ALIAS=ARCH&ARCHIVO=situacion+del+Planeamiento+general&IDCONTENIDO=79"
PGMO_DOCUMENT = "https://www.borm.es/services/anuncio/350096/pdf"
MAX_PAGES = 60
_ENTRY = re.compile(r"listaJS\[j\]\s*=\s*(\[.*?\]);", re.S)
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2}))?$")
_DOC = re.compile(r"verDoc\((\d+)\).*?>(.*?)</a>", re.S)
_TAG = re.compile(r"<[^>]+>")


def _js_text(value: str) -> str:
    value = html.unescape(_TAG.sub(" ", value))
    value = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), value)
    return re.sub(r"\s+", " ", value.replace(r"\/", "/").replace(r"\'", "'")).strip()


def _iso(value: str) -> str | None:
    match = _DATE.match(value.strip())
    if not match:
        return None
    day, month, year = (int(x) for x in match.groups()[:3])
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_result_page(source: str, page_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse one eXperta JavaScript result page, preserving all announcement types."""
    matches = list(_ENTRY.finditer(source))
    records: list[dict[str, Any]] = []
    for index, match in enumerate(matches):
        raw = re.sub(r"\s*//\d+", "", match.group(1)).replace(r"\/", "/")
        try:
            fields = ast.literal_eval(raw)
        except (ValueError, SyntaxError) as exc:
            raise ValueError("Unrecognized eXperta notice row") from exc
        if not isinstance(fields, list) or len(fields) < 12:
            raise ValueError("Incomplete eXperta notice row")
        end = matches[index + 1].start() if index + 1 < len(matches) else source.find("parent.jQuery", match.end())
        fragment = source[match.end(): end if end >= 0 else len(source)]
        attachments = []
        for doc_id, label in _DOC.findall(fragment):
            attachments.append({
                "titulo": _js_text(label),
                "url": f"{ROOT}/web/tablonEdictos.do?opcion=6&idDoc={doc_id}&entidad=30034&idioma=1",
            })
        document_key = str(fields[0]).strip()
        reference = str(fields[1]).strip()
        title = _js_text(str(fields[4]))
        publication_raw = str(fields[6]).strip()
        end_raw = str(fields[7]).strip()
        department = _js_text(str(fields[9]))
        organ = _js_text(str(fields[8]))
        expediente = _js_text(str(fields[11]))
        if not title:
            continue
        stable_key = document_key or reference or title
        rec: dict[str, Any] = {
            "id": "ricote-eXperta-" + hashlib.sha256(stable_key.encode("utf-8")).hexdigest()[:20],
            "fuente": "eXperta PAEMUR Ricote",
            "documento_id": document_key or None,
            "titulo": title,
            "url": page_url,
            "categoria": "Anuncio",
            "procedencia": ", ".join(x for x in (department, organ) if x) or None,
            "referencia": reference or None,
            "expediente": expediente or None,
            "fecha_publicacion": _iso(publication_raw),
            "fecha_fin": _iso(end_raw),
            "descripcion": _js_text(str(fields[5])) or None,
            "adjuntos": attachments,
        }
        records.append({k: v for k, v in rec.items() if v is not None})
    return records


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str, str]] = []
        self._href: str | None = None
        self._attrs: dict[str, str] = {}
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._attrs = {k: v or "" for k, v in attrs}
            self._href = self._attrs.get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join("".join(self._text).split()), self._attrs.get("class", "")))
            self._href = None


def next_page_urls(page: str, current_url: str) -> list[str]:
    """Return explicit next/page links when the portal presents pagination."""
    parser = _Links()
    parser.feed(page)
    output = []
    for href, label, classes in parser.links:
        parsed = urlparse(urljoin(current_url, html.unescape(href)))
        query = parse_qs(parsed.query)
        page_value = query.get("pagina", query.get("page", []))
        if parsed.netloc == urlparse(ROOT).netloc and page_value and (
            re.search(r"next|siguiente|pr[oó]xima|pagination|paginaci[oó]n", f"{label} {classes}", re.I)
        ):
            output.append(urlunparse(parsed))
    return list(dict.fromkeys(output))


def merge_result_pages(pages: list[str], board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Union multiple result pages by their stable notice IDs."""
    records: dict[str, dict[str, Any]] = {}
    for page in pages:
        for record in parse_result_page(page, board_url):
            records.setdefault(record["id"], record)
    return list(records.values())


class RicoteAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the complete public eXperta board without subject/date filtering."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or ROOT)

    @staticmethod
    def _get(url: str, opener: Any = urlopen) -> str:
        request = Request(url, headers={"User-Agent": USER_AGENT})
        fetch = opener.open if hasattr(opener, "open") else opener
        with fetch(request, timeout=45) as response:
            body = response.read(8_000_001)
            if len(body) > 8_000_000:
                raise ValueError("Ricote notice board response exceeds 8 MB")
            charset = response.headers.get_content_charset() or "ISO-8859-15"
            return body.decode(charset, errors="replace")

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != urlparse(ROOT).hostname:
            raise ValueError(f"Unexpected Ricote board host: {board_url}")
        # A session cookie is initialized by the listing page. The board search
        # defaults to a 90-day range, so send empty dates and blank category and
        # origin values to collect all currently exposed notices.
        import http.cookiejar
        import urllib.request
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        initial = self._get(board_url, opener)
        listing = urljoin(ROOT, "/web/tablonEdictos.do")
        params = {"opcion": "5", "idDoc": "", "fechaDesde": "", "fechaHasta": "", "desc": "", "referencia": "", "tip_pub": "", "procedencia": ""}
        results_url = listing + "?" + urlencode(params)
        page = self._get(results_url, opener)
        # Explicit public pagination, if enabled by the portal, is followed
        # until it ends. Duplicate pages and the safety cap are reported.
        pages = [page]
        visited = {results_url}
        truncated = False
        while True:
            candidates = next_page_urls(pages[-1], results_url)
            fresh = [u for u in candidates if u not in visited]
            if not candidates:
                break
            if not fresh:
                truncated = True
                break
            if len(pages) >= MAX_PAGES:
                truncated = True
                break
            page_url = fresh[0]
            visited.add(page_url)
            try:
                pages.append(self._get(page_url, opener))
            except Exception:
                truncated = True
                break
        records = merge_result_pages(pages, board_url)
        by_id = {record["id"]: record for record in records}
        if not by_id:
            # The portal's empty result is a valid, explicit empty array. An
            # unexpected response with neither rows nor its result envelope is
            # a failed read, surfaced by anuncios_runner as blocked.
            if "function cargarLista()" not in page or "parent.jQuery(\"#listaTablon\")" not in page:
                raise ValueError("Ricote response is not a recognizable notice-board result")
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, len(pages) - 1), truncated=truncated)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        row = {
            "id": "ricote-pgmo-vigente-2008",
            "municipio": "Ricote",
            "codigo_ine": "30034",
            "titulo": "Plan General Municipal de Ordenación de Ricote (PGMO)",
            "tipo": "planeamiento_general",
            "fase": "vigente según situación del planeamiento CARM",
            "fecha": None,
            "fecha_publicacion": "2008-08-28",
            "url": PLANNING_SOURCE,
            "url_documento": PGMO_DOCUMENT,
            "source": "CARM",
            "origen": "planeamiento_general_vigente",
            "estado_planeamiento_url": PLANNING_STATUS,
            "publication_ready": False,
            "lat": None,
            "lon": None,
            "geometry": None,
            "geometry_status": "El visor regional declara la cartografía de Ricote actualizada en diciembre de 2009 y de carácter informativo; no se asigna geometría.",
        }
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": PLANNING_SOURCE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(Path(out_jsonl))

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
