"""Teverga public announcement boards and Asturias planning registry."""
from __future__ import annotations

import json
import re
import base64
from datetime import date
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.request import HTTPCookieProcessor, Request, build_opener

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

CURRENT_BOARD = "https://teverga.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx"
LEGACY_BOARD = "https://teverga.sede.e-ayuntamiento.es/informacionpublica/infopublica"
HOME = "https://teverga.sede.e-ayuntamiento.es/"
PLANNING = "https://www54.asturias.es/rpgur/action/gestionConsulta?idInstrumento=1815&method=retrieve"
CURRENT_HOST = "teverga.sedelectronica.e-ayuntamiento.es"
LEGACY_HOST = "teverga.sede.e-ayuntamiento.es"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso(value: str | None) -> str | None:
    match = _DMY.match((value or "").strip())
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _text(value: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", value)).split())


def _links(html: str) -> list[tuple[str, str, dict[str, str]]]:
    parsed = _Page()
    parsed.feed(html)
    return parsed.links


class _Page(HTMLParser):
    """Small deterministic DOM-like parser for the two public notice systems."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tag_stack: list[str] = []
        self.attrs_stack: list[dict[str, str]] = []
        self.texts: list[str] = []
        self.links: list[tuple[str, str, dict[str, str]]] = []
        self.rows: list[list[dict[str, Any]]] = []
        self.row_tables: list[str] = []
        self._table_id = ""
        self._row: list[dict[str, Any]] | None = None
        self._cell: dict[str, Any] | None = None
        self._anchor: dict[str, Any] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {k: v or "" for k, v in attrs}
        if tag == "table":
            self._table_id = attrs_dict.get("id", "")
        self.tag_stack.append(tag)
        self.attrs_stack.append(attrs_dict)
        if tag == "tr":
            self._row = []
        elif tag in {"td", "th"} and self._row is not None:
            self._cell = {"class": attrs_dict.get("class", ""), "text": "", "links": []}
        elif tag == "a":
            self._anchor = {"href": attrs_dict.get("href", ""), "title": attrs_dict.get("title", ""), "text": ""}
        elif tag == "img" and self._cell is not None and attrs_dict.get("alt"):
            self._cell["text"] += attrs_dict["alt"]

    def handle_data(self, data: str) -> None:
        self.texts.append(data)
        if self._cell is not None:
            self._cell["text"] += data
        if self._anchor is not None:
            self._anchor["text"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor is not None:
            link = (self._anchor["href"], _text(self._anchor["text"]), self._anchor)
            self.links.append(link)
            if self._cell is not None:
                self._cell["links"].append(link)
            self._anchor = None
        elif tag in {"td", "th"} and self._cell is not None and self._row is not None:
            self._cell["text"] = _text(self._cell["text"])
            self._row.append(self._cell)
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self.rows.append(self._row)
            self.row_tables.append(self._table_id)
            self._row = None
        elif tag == "table":
            self._table_id = ""
        if self.tag_stack:
            # Tolerate malformed legacy markup; only parser bookkeeping is needed.
            idx = len(self.tag_stack) - 1 - self.tag_stack[::-1].index(tag) if tag in self.tag_stack else -1
            if idx >= 0:
                self.tag_stack = self.tag_stack[:idx]
                self.attrs_stack = self.attrs_stack[:idx]


def _parse_legacy(html: str) -> list[dict[str, Any]]:
    parsed = _Page()
    parsed.feed(html)
    # The legacy page groups notices from several administrations in separate
    # tables. Follow its explicit "Nuestro Ayuntamiento" category anchor only.
    municipal_table_ids = {
        "tabla" + match.group(1)
        for href, label, _ in parsed.links
        if "nuestro ayuntamiento" in label.lower()
        for match in [re.search(r"#l(\d+)$", href)]
        if match
    }
    out = []
    for table_id, row in zip(parsed.row_tables, parsed.rows):
        if municipal_table_ids and table_id not in municipal_table_ids:
            continue
        by_class = {cell["class"]: cell for cell in row}
        title = by_class.get("listaPublicacionesDescripcion", {}).get("text", "")
        if not title:
            continue
        publish = _iso(by_class.get("listaPublicacionesFechaPublicacion", {}).get("text"))
        end = _iso(by_class.get("listaPublicacionesFechaFin", {}).get("text"))
        detail = next((link[0] for cell in row for link in cell["links"] if "infopublica_ver.action" in link[0]), "")
        ident = re.search(r"[?&]id=(\d+)", detail)
        if not ident:
            continue
        out.append({
            "id": f"teverga-legacy-{ident.group(1)}", "fuente": "tablón_legado",
            "sede": LEGACY_HOST, "documento_id": ident.group(1), "titulo": title,
            "categoria": "01. Nuestro Ayuntamiento",
            "url": re.sub(r";jsessionid=[^?;]+", "", urljoin(LEGACY_BOARD, detail), flags=re.I), "fecha_publicacion": publish,
            "fecha_fin": end,
        })
    return out


def _parse_current(html: str) -> list[dict[str, Any]]:
    parsed = _Page()
    parsed.feed(html)
    out = {}
    for row in parsed.rows:
        links = [link[0] for cell in row for link in cell["links"]]
        detail = next((href for href in links if re.search(r"/anuncio\.aspx\?id=\d+", href, re.I)), None)
        if not detail:
            continue
        ident = re.search(r"[?&]id=(\d+)", detail)
        if not ident:
            continue
        title = next((link[2].get("title", "").removeprefix("Haga clic aquí para ver el anuncio") for cell in row for link in cell["links"] if link[0] == detail), "")
        # Current Sedipualba listing places title in the image alt attribute.
        if not title:
            title = next((cell["text"] for cell in row if cell["text"]), "")
        date_text = next((cell["text"] for cell in row if re.search(r"\d{2}/\d{2}/\d{4}", cell["text"])), "")
        dates = re.findall(r"\d{2}/\d{2}/\d{4}", date_text)
        out[ident.group(1)] = {
            "id": f"teverga-sedipualba-{ident.group(1)}", "fuente": "tablón_municipal",
            "sede": CURRENT_HOST, "documento_id": ident.group(1),
            "titulo": title.strip(), "url": urljoin(CURRENT_BOARD, detail),
            "fecha_publicacion": _iso(dates[0]) if dates else None,
            "fecha_fin": _iso(dates[1]) if len(dates) > 1 else None,
        }
    return list(out.values())


def _add_detail(record: dict[str, Any], html: str, base: str) -> None:
    parsed = _Page()
    parsed.feed(html)
    text = " ".join(parsed.texts)
    # Read text and documents directly from link anchors; retain every official file URL.
    links = []
    for href, title, _ in parsed.links:
        absolute = urljoin(base, href)
        host = urlparse(absolute).hostname or ""
        if host not in {CURRENT_HOST, LEGACY_HOST}:
            continue
        path = urlparse(absolute).path.lower()
        if path.endswith("/tablondeanuncios/documento.aspx"):
            links.append({"titulo": title or None, "url": absolute})
        elif path.endswith("/informacionpublica/infopublica_descargar.action"):
            encoded = parse_qs(urlparse(absolute).query).get("nombre", [""])[0]
            try:
                filename = base64.b64decode(encoded + "==").decode("latin-1") if encoded else ""
            except (ValueError, UnicodeDecodeError):
                filename = ""
            links.append({"titulo": filename or title or None, "url": absolute})
    if links:
        record["adjuntos"] = links
    # Current board makes the announcement code and signed publication timestamp explicit.
    code = re.search(r"C[oó]digo de anuncio:\s*(\d+)", html, re.I)
    if code:
        record["codigo_anuncio"] = code.group(1)
    stamp = re.search(r"Sello de tiempo\s*(\d{2}/\d{2}/\d{4})", html, re.I)
    if stamp and not record.get("fecha_publicacion"):
        record["fecha_publicacion"] = _iso(stamp.group(1))


class TevergaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.aytoteverga.org")
        self._opener = build_opener(HTTPCookieProcessor())
        self.pages_visited: list[str] = []

    def _fetch(self, url: str, referer: str | None = None) -> str:
        headers = {"User-Agent": "homes-municipio-teverga/1.0"}
        if referer:
            headers["Referer"] = referer
        request = Request(url, headers=headers)
        with self._opener.open(request, timeout=40) as response:
            body = response.read(4_000_001)
            if len(body) > 4_000_000:
                raise ValueError(f"Teverga page exceeds 4 MB: {url}")
            charset = response.headers.get_content_charset() or "utf-8"
            self.pages_visited.append(response.geturl())
            return body.decode(charset, "replace")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Visit current and legacy municipal lists; only the official Ayuntamiento rows
        # in the historic page are in scope. Other administration tables are excluded.
        self.pages_visited = []
        current_html = self._fetch(CURRENT_BOARD)
        current = _parse_current(current_html)
        if not current:
            raise ValueError(f"Current Teverga municipal notice board returned no parseable records: {CURRENT_BOARD}")
        legacy_html = self._fetch(LEGACY_BOARD, HOME)
        legacy = _parse_legacy(legacy_html)
        if not legacy:
            raise ValueError(f"Legacy Teverga municipal archive returned no parseable records: {LEGACY_BOARD}")
        rows_by_id = {row["id"]: row for row in [*legacy, *current]}
        # Both listing HTML pages are static, non-paginated snapshots at review
        # time. Surface any future exposed next/page link as an incomplete crawl.
        page_links = [
            label.lower() for _, label, attrs in _links(current_html) + _links(legacy_html)
            if re.search(r"next|siguiente|p[aá]gina\s+\d+", label.lower())
        ]
        truncated = bool(page_links)
        legacy_dates = [row["fecha_publicacion"] for row in legacy if row.get("fecha_publicacion")]
        current_dates = [row["fecha_publicacion"] for row in current if row.get("fecha_publicacion")]
        if legacy_dates and current_dates:
            # The legacy archive promises records before 2026-08-27; the current
            # board's oldest visible item is 2026-08-28. This seam is not represented
            # by either public list, so do not mark the union as complete.
            seam_days = (date.fromisoformat(min(current_dates)) - date.fromisoformat(max(legacy_dates))).days
            truncated = truncated or seam_days > 1
        failures = []
        # Detail pages expose files and descriptive metadata not present in the list.
        for row in rows_by_id.values():
            try:
                page = self._fetch(row["url"], LEGACY_BOARD if row["fuente"] == "tablón_legado" else CURRENT_BOARD)
                _add_detail(row, page, row["url"])
            except Exception as exc:  # retain list row but report incomplete detail coverage
                failures.append((row["url"], type(exc).__name__))
        return BoardResult(board_url=board_url, anuncios=list(rows_by_id.values()), clicks=len(self.pages_visited),
                           truncated=truncated or bool(failures))

    @staticmethod
    def parse_legacy(html: str) -> list[dict[str, Any]]:
        return _parse_legacy(html)

    @staticmethod
    def parse_legacy_pages(pages: list[str]) -> list[dict[str, Any]]:
        """Union consecutive archive pages by their official notice identifier."""
        records: dict[str, dict[str, Any]] = {}
        for page in pages:
            for record in _parse_legacy(page):
                records.setdefault(record["id"], record)
        return list(records.values())

    @staticmethod
    def parse_current(html: str) -> list[dict[str, Any]]:
        return _parse_current(html)

    @staticmethod
    def parse_projects(html: str) -> list[dict[str, Any]]:
        parsed = _Page()
        parsed.feed(html)
        text = " ".join(parsed.texts)
        required = ("TEVERGA", "Plan General de Ordenación de Teverga - vigente", "C-0314/06", "Vigente")
        if not all(token.lower() in text.lower() for token in required):
            raise ValueError("Asturias planning registry no longer exposes the verified current Teverga plan")
        links = [urljoin(PLANNING, href) for href, _, _ in parsed.links if "id_instrumento=1815" in href.lower() or "20070714su1.pdf" in href.lower()]
        document = next((url for url in links if "20070714Su1.pdf" in url), None)
        map_url = next((url for url in links if "id_instrumento=1815" in url), None)
        row = {
            "id": "teverga-plan-rpgur-1815", "municipio": "Teverga", "codigo_ine": "33072",
            "titulo": "Plan General de Ordenación de Teverga - vigente", "tipo": "planeamiento_general",
            "fase": "vigente", "expediente": "C-0314/06", "url": PLANNING,
            "fecha_acuerdo_aprobacion_definitiva": "2007-03-01",
            "fecha_publicacion": "2007-07-14",
            "fecha_publicacion_prioridades": "2002-07-31",
            "fecha_publicacion_aprobacion_inicial": "2004-03-03",
            "fecha_acuerdo_aprobacion_provisional": "2006-01-13",
            "source": "Principado de Asturias - Registro de Planeamiento y Gestión Urbanística",
            "origen": "registro_planeamiento_asturias", "publication_ready": False,
            "geometry_status": "El registro remite a visor oficial; no se extrae geometría",
        }
        if document:
            row["url_documento"] = document
        if map_url:
            row["url_mapa"] = map_url
        return [row]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        html = self._fetch(PLANNING)
        rows = self.parse_projects(html)
        self._write(out_jsonl, rows)
        return {"status": "ok", "rows": len(rows), "source": PLANNING, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público oficial de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
