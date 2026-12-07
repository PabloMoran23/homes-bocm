"""Official O Páramo municipal notice mirrors and SIOTUGA plan record."""
from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.error
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

SEAT_URL = "https://concellodeparamo.sedelectronica.gal/"
SITE_ROOT = "http://www.concellodeparamo.es/portal_localweb/"
EDICTOS_URL = SITE_ROOT + "p_156_contenedor1_ayto_paramo.jsp?seccion=s_ldoc_d11_v1.jsp&codbusqueda=357&language=gl&codResi=8&codMenuPN=372&codMenu=383&layout=p_156_contenedor1_ayto_paramo.jsp&level=1"
EMPLOYMENT_URL = SITE_ROOT + "p_156_contenedor1_ayto_paramo.jsp?seccion=s_ldoc_d11_v1.jsp&codbusqueda=739&language=gl&codResi=8&codMenuPN=386&codMenu=388&layout=p_156_contenedor1_ayto_paramo.jsp&level=1"
ORDENANZAS_URL = SITE_ROOT + "p_156_contenedor1_ayto_paramo.jsp?seccion=s_ldoc_d11_v1.jsp&codbusqueda=354&language=gl&codResi=8&codMenuPN=372&codMenuSN=379&codMenu=380&layout=p_156_contenedor1_ayto_paramo.jsp&level=1"
REGULAMENTOS_URL = SITE_ROOT + "p_156_contenedor1_ayto_paramo.jsp?seccion=s_ldoc_d11_v1.jsp&codbusqueda=358&language=gl&codResi=8&codMenuPN=372&codMenuSN=379&codMenu=381&layout=p_156_contenedor1_ayto_paramo.jsp&level=1"
TAXAS_URL = SITE_ROOT + "p_156_contenedor1_ayto_paramo.jsp?seccion=s_ldoc_d11_v1.jsp&codbusqueda=355&language=gl&codResi=8&codMenuPN=372&codMenuSN=379&codMenu=382&layout=p_156_contenedor1_ayto_paramo.jsp&level=1"
PLAN_URL = "https://siotuga.xunta.gal/siotuga/urb"
USER_AGENT = "homes-municipio-o-paramo/1.0"


def _text(value: str) -> str:
    return " ".join(value.split())


class _Page(HTMLParser):
    """Collect links and row cells without relying on third-party parsers."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._anchor: list[str] = []
        self.rows: list[list[str]] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        if tag == "a":
            self._href = attrs.get("href") or ""
            self._anchor = []
        elif tag == "tr":
            self._row = []
        elif tag in {"td", "th"} and self._row is not None:
            self._cell = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._anchor.append(data)
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((_text("".join(self._anchor)), self._href))
            self._href = None
        elif tag in {"td", "th"} and self._cell is not None:
            self._row.append(_text("".join(self._cell)))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self.rows.append(self._row)
            self._row = None


def _fetch(url: str, *, timeout: float = 25) -> tuple[str, str]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError(f"Source page exceeds 2 MB: {url}")
        charset = response.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, "replace"), response.geturl()


def _date(value: str) -> str | None:
    value = _text(value)
    iso = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", value)
    if iso:
        try:
            return date(int(iso[1]), int(iso[2]), int(iso[3])).isoformat()
        except ValueError:
            return None
    match = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", value)
    if match:
        try:
            return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
        except ValueError:
            return None
    months = {"xaneiro": 1, "enero": 1, "febreiro": 2, "febrero": 2,
              "marzo": 3, "marzo": 3, "abril": 4, "maio": 5, "mayo": 5,
              "xuño": 6, "junio": 6, "xullo": 7, "julio": 7,
              "agosto": 8, "setembro": 9, "septiembre": 9, "outubro": 10,
              "octubre": 10, "novembro": 11, "noviembre": 11, "decembro": 12,
              "diciembre": 12}
    match = re.search(r"(\d{1,2})\s+de\s+([a-záéíóúñ]+)\s+de\s+(\d{4})", value, re.I)
    if match and match[2].lower() in months:
        try:
            return date(int(match[3]), months[match[2].lower()], int(match[1])).isoformat()
        except ValueError:
            return None
    return None


def _listing_links(page_html: str, page_url: str) -> tuple[list[tuple[str, str]], list[str]]:
    page = _Page()
    page.feed(page_html)
    docs = []
    pages = []
    for title, href in page.links:
        absolute = urljoin(page_url, href)
        parsed = urlparse(absolute)
        if parsed.hostname != "www.concellodeparamo.es":
            continue
        params = parse_qs(parsed.query)
        if params.get("seccion", [""])[0] == "s_fdoc_d4_v1.jsp" and params.get("contenido"):
            if title:
                docs.append((title, absolute))
        if params.get("numeroPagina") and re.search(r"seguinte|next|›|»|>\s*$", title, re.I):
            pages.append(absolute)
    return docs, pages


def parse_notice_detail(page_html: str, detail_url: str, title: str, category: str) -> dict[str, Any]:
    page = _Page()
    page.feed(page_html)
    text = _text(html.unescape(re.sub(r"<[^>]*>", " ", page_html)))
    params = parse_qs(urlparse(detail_url).query)
    doc_key = (params.get("contenido") or [None])[0]
    if not doc_key:
        raise ValueError(f"Municipal document has no stable content identifier: {detail_url}")
    creation = re.search(r"Data de creación:\s*(.*?)(?:Data de publicación:|$)", text, re.I)
    published = re.search(r"Data de publicación:\s*(.*?)(?:Entrada en vigor:|$)", text, re.I)
    end = re.search(r"(?:Data fin|Data de finalización|Data de remate):\s*(.*?)(?:\s|$)", text, re.I)
    files = []
    for label, href in page.links:
        absolute = urljoin(detail_url, href)
        if "/RecursosWeb/DOCUMENTOS/" in urlparse(absolute).path:
            files.append({"titulo": label or None, "url": absolute})
    source_id = f"concellodeparamo-{doc_key}"
    return {
        "id": "o-paramo-aviso-" + hashlib.sha256(source_id.encode()).hexdigest()[:20],
        "fuente": "concellodeparamo.es",
        "sede": "www.concellodeparamo.es",
        "documento_id": doc_key,
        "titulo": title,
        "url": detail_url,
        "fecha_publicacion": _date(published.group(1)) if published else None,
        "fecha_creacion": _date(creation.group(1)) if creation else None,
        "fecha_fin": _date(end.group(1)) if end else None,
        "categoria": category,
        "procedimiento": None,
        "descripcion": None,
        "adjuntos": files,
        "expediente": None,
        "source_list": {
            "Oferta de Emprego Municipal": EMPLOYMENT_URL,
            "Ordenanzas": ORDENANZAS_URL,
            "Regulamentos": REGULAMENTOS_URL,
            "Taxas": TAXAS_URL,
            "Edictos": EDICTOS_URL,
        }[category],
    }


def parse_plan(html: str) -> list[dict[str, Any]]:
    page = _Page()
    page.feed(html)
    matches = [row for row in page.rows if row and row[0].strip() == "27043" and
               any("Plan Básico Municipal" in cell for cell in row)]
    if len(matches) != 1:
        raise ValueError(f"SIOTUGA should expose one O Páramo Plan Básico Municipal row; got {len(matches)}")
    row = matches[0]
    approval = next((_date(cell) for cell in row if _date(cell)), None)
    if not approval:
        raise ValueError("SIOTUGA O Páramo plan row has no explicit approval date")
    name = next((cell for cell in row if "Plan Básico Municipal" in cell), "Plan Básico Municipal")
    return [{
        "id": "o-paramo-plan-27043-pbm-20230213",
        "municipio": "O Páramo", "codigo_ine": "27043",
        "titulo": f"{name} de O Páramo",
        "tipo": "planeamiento urbanístico", "fase": "aprobación definitiva",
        "fecha": approval, "fecha_aprob": approval, "fecha_publicacion": None,
        "url": PLAN_URL, "source": "Xunta de Galicia - SIOTUGA",
        "origen": "planeamento_xeral", "lat": None, "lon": None,
        "geometry": None, "publication_ready": False,
        "geometry_status": "SIOTUGA identifies the plan but no verified geometry was extracted",
    }]


class OParamoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "http://www.concellodeparamo.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        notices: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False
        # The primary official seat currently redirects to itself. Do not bypass
        # its access/session behavior; retain the gap and read the municipal mirrors.
        try:
            _fetch(board_url)
        except Exception:
            truncated = True

        sources = ((EDICTOS_URL, "Edictos"), (EMPLOYMENT_URL, "Oferta de Emprego Municipal"),
                   (ORDENANZAS_URL, "Ordenanzas"), (REGULAMENTOS_URL, "Regulamentos"),
                   (TAXAS_URL, "Taxas"))
        for list_url, category in sources:
            next_url: str | None = list_url
            visited: set[str] = set()
            while next_url:
                canonical = next_url
                if canonical in visited:
                    truncated = True
                    break
                visited.add(canonical)
                try:
                    page_html, final_url = _fetch(canonical)
                except Exception:
                    truncated = True
                    break
                pages_visited += 1
                if urlparse(final_url).hostname != "www.concellodeparamo.es":
                    truncated = True
                    break
                docs, page_links = _listing_links(page_html, final_url)
                if category == "Edictos" and not docs and "Edictos" not in page_html:
                    truncated = True
                for title, detail_url in docs:
                    try:
                        detail_html, detail_final = _fetch(detail_url)
                        pages_visited += 1
                        if urlparse(detail_final).hostname != "www.concellodeparamo.es":
                            truncated = True
                            continue
                        rec = parse_notice_detail(detail_html, detail_final, title, category)
                        notices.setdefault(rec["id"], rec)
                    except Exception:
                        truncated = True
                next_url = next((u for u in page_links if u not in visited), None)

        return BoardResult(board_url=board_url, anuncios=list(notices.values()),
                           clicks=max(0, pages_visited - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        html, _ = _fetch(PLAN_URL)
        return self._write(out_jsonl, parse_plan(html))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
