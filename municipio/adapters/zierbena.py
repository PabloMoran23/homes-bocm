"""Public municipal notice board and planning feed for Zierbena."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_ES = "https://www.zierbena.net/es-ES/Ayuntamiento/Tablondeanuncios/Paginas/default.aspx"
BOARD_EU = "https://www.zierbena.net/eu-ES/Udala/Iragarkitaula/Orriak/default.aspx"
PLANNING = "https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/Paginas/plan-general-de-ordenacion-urbana.aspx"
INITIAL_APPROVAL = "https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/Paginas/PGOU_03-Aprobacioninicial.aspx"
PORT_MODIFICATION = "https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/Paginas/2026-modificacion-puntual-de-las-normas-subsidiarias-de-zierbena-relativas-a-la-zona-de-servicios-de-el-puerto.aspx"
_DATE_PREFIX = re.compile(r"^(\d{4})(\d{2})(\d{2})-")
_SIZE = re.compile(r"\s*\(PDF\s+[\d,.]+\s*(?:KB|MB)\)\s*$", re.I)
_PAGER = re.compile(r"[?&]page=(\d+)", re.I)
_RESULTS = re.compile(r"Resultados\s+\d+\s*-\s*\d+\s+de\s+(\d+)", re.I)
_RESULTS_EU = re.compile(r"guztira\s+(\d+)", re.I)
MAX_PAGES_PER_BOARD = 40


class _BoardHTML(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.docs: list[tuple[str, str]] = []
        self.pages: set[int] = set()
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "a":
            href = attrs_dict.get("href") or ""
            if "/Documents/" in href and href.lower().endswith(".pdf"):
                self._href = href
                self._anchor = []
            else:
                self._href = None
                self._anchor = None
            match = _PAGER.search(href)
            if match:
                self.pages.add(int(match.group(1)))

    def handle_data(self, data: str) -> None:
        self.text.append(data)
        if getattr(self, "_anchor", None) is not None:
            self._anchor.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and getattr(self, "_anchor", None) is not None:
            title = " ".join("".join(self._anchor).split())
            title = _SIZE.sub("", title).strip()
            if title and self._href:
                self.docs.append((title, self._href))
            self._href = None
            self._anchor = None


def _doc_key(url: str) -> str:
    """Use the municipality's shared bilingual file name as identity."""
    leaf = urlparse(url).path.rsplit("/", 1)[-1]
    leaf = re.sub(r"-(?:cas|eus)(?=\.pdf$)", "", leaf, flags=re.I)
    return leaf.lower()


def _document_date(url: str) -> str | None:
    """Return a date encoded in the source filename, without labeling it publication."""
    match = _DATE_PREFIX.match(urlparse(url).path.rsplit("/", 1)[-1])
    if not match:
        return None
    try:
        return date(int(match[1]), int(match[2]), int(match[3])).isoformat()
    except ValueError:
        return None


def parse_board_page(page_html: str, page_url: str) -> tuple[list[dict[str, Any]], set[int], int | None]:
    parser = _BoardHTML()
    parser.feed(page_html)
    text = " ".join(parser.text)
    count_match = _RESULTS.search(text) or _RESULTS_EU.search(text)
    total = int(count_match[1]) if count_match else None
    output = []
    for title, href in parser.docs:
        source_url = urljoin(page_url, href)
        key = _doc_key(source_url)
        output.append({
            "documento_id": key,
            "titulo": title,
            "url": source_url,
            "fecha_documento": _document_date(source_url),
        })
    return output, parser.pages, total


def _default_fetch(url: str, user_agent: str) -> str:
    request = Request(url, headers={"User-Agent": user_agent})
    with urlopen(request, timeout=30) as response:
        raw = response.read(3_000_001)
        if len(raw) > 3_000_000:
            raise ValueError(f"Respuesta demasiado grande: {url}")
        return raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def _crawl_board(
    board_url: str,
    *,
    fetch: Callable[[str], str],
    max_pages: int = MAX_PAGES_PER_BOARD,
) -> tuple[dict[str, dict[str, Any]], list[str], bool, int | None]:
    pending = [board_url]
    visited: set[str] = set()
    docs: dict[str, dict[str, Any]] = {}
    expected_total: int | None = None
    truncated = False
    while pending:
        url = pending.pop(0)
        canonical = url.split("#", 1)[0]
        if parse_qs(urlparse(canonical).query).get("page") == ["1"]:
            canonical = canonical.split("?", 1)[0]
        if canonical in visited:
            continue
        if len(visited) >= max_pages:
            truncated = True
            break
        visited.add(canonical)
        try:
            html = fetch(canonical)
        except Exception:  # Keep successful pages from the other language/source.
            truncated = True
            continue
        rows, page_numbers, total = parse_board_page(html, canonical)
        if total is not None:
            if expected_total is not None and total != expected_total:
                truncated = True
            expected_total = total
        if not rows and total != 0:
            truncated = True
            continue
        for rec in rows:
            docs.setdefault(rec["documento_id"], rec)
        for number in sorted(page_numbers):
            next_url = f"{board_url.split('?', 1)[0]}?page={number}"
            if next_url not in visited and next_url not in pending:
                pending.append(next_url)
        # Pager windows may omit later pages until the next page is loaded.
        if expected_total and len(docs) < expected_total and not pending:
            discovered = max([1, *[int((parse_qs(urlparse(u).query).get("page") or ["1"])[0]) for u in visited]])
            page_size = max(1, len(rows))
            next_number = discovered + 1
            if next_number * page_size < expected_total:
                pending.append(f"{board_url.split('?', 1)[0]}?page={next_number}")
    if expected_total is not None and len(docs) < expected_total:
        truncated = True
    return docs, sorted(visited), truncated, expected_total


class ZierbenaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for Zierbena's public, paginated Spanish and Basque boards."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.zierbena.net")
        self.capture_report: dict[str, Any] = {}

    def read_anuncios(self, board_url: str) -> BoardResult:
        user_agent = str(self.config.get("user_agent") or "homes-municipio-zierbena/1.0")
        mirrors = list(dict.fromkeys([board_url, *self.config.get("mirror_urls", [BOARD_EU])]))
        union: dict[str, dict[str, Any]] = {}
        pages: list[str] = []
        truncated = False
        expected: dict[str, int | None] = {}
        for source in mirrors:
            records, visited, source_truncated, total = _crawl_board(
                source, fetch=lambda url: _default_fetch(url, user_agent)
            )
            pages.extend(visited)
            truncated = truncated or source_truncated
            expected[source] = total
            for key, rec in records.items():
                existing = union.get(key)
                if existing is None:
                    union[key] = {
                        "id": "zierbena-tablon-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:24],
                        "fuente_original": "Tablón de anuncios municipal",
                        "sede": "www.zierbena.net",
                        "documento_id": key,
                        "titulo": rec["titulo"],
                        "url": rec["url"],
                        "fecha_publicacion": None,
                        "fecha_fin": None,
                        "fecha_documento": rec["fecha_documento"],
                        "categoria": None,
                        "procedimiento": None,
                        "descripcion": None,
                        "adjuntos": [],
                    }
                    existing = union[key]
                if rec["url"] not in existing["adjuntos"]:
                    existing["adjuntos"].append(rec["url"])
                # Prefer the Spanish listing for the canonical title and URL.
                if "/es-ES/" in rec["url"]:
                    existing["titulo"], existing["url"] = rec["titulo"], rec["url"]
        rows = [union[key] for key in sorted(union)]
        self.capture_report = {
            "pages_visited": pages,
            "pages_per_source": expected,
            "rows": len(rows),
            "truncated": truncated,
        }
        return BoardResult(board_url=board_url, anuncios=rows, clicks=max(0, len(pages) - len(mirrors)), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = [{
            "id": "zierbena-proy-pgou-2025",
            "municipio": "Zierbena",
            "codigo_ine": "48913",
            "titulo": "Plan General de Ordenación Urbana de Zierbena (PGOU)",
            "tipo": "planeamiento_urbanistico",
            "fase": "aprobación inicial",
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_acuerdo": None,
            "url": PLANNING,
            "url_documento": INITIAL_APPROVAL,
            "source": "ayuntamiento",
            "origen": "seccion_municipal_urbanismo",
            "descripcion": "En tramitación; la sección municipal publica fases hasta aprobación definitiva y documentación de aprobación inicial.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "documentos": [
                {"titulo": "Aprobación inicial del PGOU", "url": "https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/2026elpuerto/000_aprobacion-inicial.pdf"},
                {"titulo": "Anuncio en el Boletín Oficial de Bizkaia de aprobación inicial", "url": "https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/2026elpuerto/022-BOB-2025-183_OF-6492-2025.pdf"},
            ],
        }, {
            "id": "zierbena-proy-modificacion-nnss-puerto-2026",
            "municipio": "Zierbena",
            "codigo_ine": "48913",
            "titulo": "Modificación puntual de las Normas Subsidiarias relativa a la zona de servicio del Puerto de Bilbao",
            "tipo": "modificacion_planeamiento_urbanistico",
            "fase": None,
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_acuerdo": None,
            "url": PORT_MODIFICATION,
            "url_documento": "https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/2026elpuerto/025_anuncio.pdf",
            "source": "ayuntamiento",
            "origen": "seccion_municipal_urbanismo",
            "descripcion": "Página municipal con documentación urbanística, ambiental y de participación ciudadana de la modificación.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "documentos": [
                {"titulo": "Anuncio de aprobación inicial de la modificación", "url": "https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/2026elpuerto/025_anuncio.pdf"},
                {"titulo": "Adecuación normativa de la zona de servicio del Puerto de Bilbao", "url": "https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/2026elpuerto/026-actualizacion-normativa.pdf"},
                {"titulo": "Programa de participación ciudadana", "url": "https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/2026elpuerto/027-participacion-ciudadana-cas.pdf"},
                {"titulo": "Resumen ejecutivo", "url": "https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/2026elpuerto/028-resumen-ejecutivo.pdf"},
            ],
        }]
        self._write(Path(out_jsonl), rows)
        return {"status": "ok", "rows": len(rows), "source": PLANNING, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
