"""Read-only reader for Zaratamo's public notice board and notice archive."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://www.zaratamo.eus"
SITEMAP = BASE + "/sitemap.xml"
BOARD = BASE + "/es-ES/Tramites/tablonanuncios/ayuntamiento/"
TABLON_INDEX = BASE + "/es-ES/Tramites/tablonanuncios/Paginas/default.aspx"
CATEGORY_PAGES = (
    BASE + "/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/otros.aspx",
    BASE + "/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/otras.aspx",
    BASE + "/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/ordenanzas.aspx",
    BASE + "/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/actividadesmunicipales.aspx",
)
BANDOS = BASE + "/es-ES/Ayuntamiento/Actividad_municipal/Bandos_anuncios/Paginas/Bandos.aspx"
NOTICE_PATH = re.compile(
    r"^/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/\d{8}-anuncio-\d+\.aspx$",
    re.I,
)
DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
PDF_SUFFIX = re.compile(r"\.(?:pdf|docx?|xlsx?|odt|rtf)(?:$|\?)", re.I)


class ZaratamoReadError(RuntimeError):
    """The official municipal sources could not be read as public notice pages."""


def _clean(value: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", value)).split())


def _canonical(url: str) -> str:
    parts = urlsplit(url)
    host = parts.netloc.lower().removesuffix(":443")
    return urlunsplit((parts.scheme.lower(), host, parts.path, parts.query, ""))


def _iso_dates(text: str) -> list[str]:
    out = []
    for day, month, year in DATE.findall(text):
        try:
            value = date(int(year), int(month), int(day)).isoformat()
        except ValueError:
            continue
        if value not in out:
            out.append(value)
    return out


def _xml_locs(xml: str) -> list[str]:
    xml = xml.lstrip("\ufeff").removeprefix("ï»¿")
    root = ElementTree.fromstring(xml)
    return [node.text.strip() for node in root.iter() if node.tag.rsplit("}", 1)[-1] == "loc" and node.text]


def sitemap_pages(xml: str) -> list[str]:
    """Return all sitemap documents referenced by an index, preserving order."""
    xml = xml.lstrip("\ufeff").removeprefix("ï»¿")
    root = ElementTree.fromstring(xml)
    if root.tag.rsplit("}", 1)[-1] == "urlset":
        return []
    if root.tag.rsplit("}", 1)[-1] != "sitemapindex":
        raise ValueError("Unexpected Zaratamo sitemap XML root")
    return _xml_locs(xml)


def archived_notice_urls(xml: str) -> list[str]:
    urls = []
    for raw in _xml_locs(xml):
        url = _canonical(raw)
        parts = urlsplit(url)
        if parts.hostname == "www.zaratamo.eus" and NOTICE_PATH.fullmatch(parts.path):
            if url not in urls:
                urls.append(url)
    return urls


def _links(html: str, page_url: str) -> list[tuple[str, str]]:
    return [
        (_clean(label), _canonical(urljoin(page_url, unescape(href))))
        for href, label in re.findall(
            r"<a\b[^>]*href\s*=\s*['\"]([^'\"]+)['\"][^>]*>(.*?)</a\s*>",
            html,
            re.I | re.S,
        )
    ]


def _field(text: str, name: str, following: tuple[str, ...]) -> str | None:
    stops = "|".join(re.escape(x) for x in following)
    match = re.search(rf"{re.escape(name)}\s*(.*?)(?=\s+(?:{stops})\s*|$)", text, re.I)
    value = _clean(match.group(1)) if match else ""
    return value or None


def parse_notice_page(html: str, source_url: str) -> dict[str, Any]:
    """Parse one official SharePoint notice detail without inferring metadata."""
    if "Contenido de la página" not in html and "Contenido de la p\u00e1gina" not in html:
        raise ValueError(f"Not a Zaratamo notice detail page: {source_url}")
    text = _clean(html)
    title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    title = _clean(title_match.group(1)) if title_match else ""
    title = re.sub(r"^Ayuntamiento de Zaratamo\s*-\s*", "", title, flags=re.I).strip()
    following = ("Categoría:", "Tiempo de vigencia:", "Edicto o anuncio:", "Procedimiento:", "Expediente:")
    remitente = _field(text, "Remitente:", following)
    category = _field(text, "Categoría:", following)
    period = _field(text, "Tiempo de vigencia:", following)
    documents: list[dict[str, str]] = []
    for label, url in _links(html, source_url):
        path = urlsplit(url).path
        if urlsplit(url).hostname != "www.zaratamo.eus":
            continue
        if path.startswith(("/TablonDocumentos/", "/TablonFirmas/")) and PDF_SUFFIX.search(url):
            record = {"titulo": label, "url": url}
            if record not in documents:
                documents.append(record)
    # Derive the notice title from the published document caption when present.
    primary_document = next(
        (item["titulo"] for item in documents if urlsplit(item["url"]).path.startswith("/TablonDocumentos/")),
        None,
    )
    if primary_document:
        title = primary_document
    if not title:
        raise ValueError(f"Zaratamo notice has no published title: {source_url}")
    # These are the source's advertised validity dates, not a separately
    # documented publication timestamp.
    period_dates = _iso_dates(period or "")
    # Prefer the notice's published document for cross-list deduplication;
    # fall back to its official detail page when there is no linked document.
    document_identity = next(
        (item["url"] for item in documents if urlsplit(item["url"]).path.startswith("/TablonDocumentos/")),
        _canonical(source_url),
    )
    page_id = hashlib.sha256(_canonical(document_identity).encode()).hexdigest()[:20]
    return {
        "id": "zaratamo-anuncio-" + page_id,
        "fuente": "zaratamo_tablon",
        "sede": "www.zaratamo.eus",
        "url": _canonical(source_url),
        "titulo": title,
        "remitente": remitente,
        "categoria": category,
        "fecha_publicacion": None,
        "fecha_fin": None,
        "fecha_inicio_vigencia": period_dates[0] if period_dates else None,
        "fecha_fin_vigencia": period_dates[1] if len(period_dates) > 1 else None,
        "expediente": _field(text, "Expediente:", ("Procedimiento:", "Edicto o anuncio:", "Ficheros disponibles:")),
        "procedimiento": _field(text, "Procedimiento:", ("Edicto o anuncio:", "Ficheros disponibles:")),
        "descripcion": None,
        "adjuntos": documents,
    }


def parse_bandos_page(html: str, source_url: str) -> list[dict[str, Any]]:
    """Parse all linked documents on the municipality's Bandos public list."""
    if "Bandos" not in _clean(html):
        raise ValueError(f"Not the Zaratamo Bandos page: {source_url}")
    rows = []
    for title, url in _links(html, source_url):
        if not title or urlsplit(url).hostname != "www.zaratamo.eus" or not PDF_SUFFIX.search(url):
            continue
        if not urlsplit(url).path.startswith(("/es-ES/Ayuntamiento/", "/Ayuntamiento/", "/Documentos/", "/TablonDocumentos/")):
            continue
        identity = hashlib.sha256(_canonical(url).encode()).hexdigest()[:20]
        rows.append({
            "id": "zaratamo-anuncio-" + identity,
            "fuente": "zaratamo_bandos",
            "sede": "www.zaratamo.eus",
            "url": _canonical(source_url),
            "titulo": title,
            "categoria": "Bandos y anuncios",
            "fecha_publicacion": None,
            "fecha_fin": None,
            "fecha_inicio_vigencia": None,
            "fecha_fin_vigencia": None,
            "expediente": None,
            "procedimiento": None,
            "descripcion": None,
            "adjuntos": [{"titulo": title, "url": url}],
        })
    return rows


class ZaratamoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or BASE)

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[str], str] | None = None,
    ) -> BoardResult:
        """Read the current board, its public sitemap archive, and Bandos list."""
        visited: set[str] = set()
        truncated = False

        def get(url: str) -> str:
            nonlocal truncated
            canonical = _canonical(url)
            visited.add(canonical)
            if fetch is not None:
                return fetch(canonical)
            request = Request(canonical, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-zaratamo/1.0")})
            with urlopen(request, timeout=30) as response:
                data = response.read(4_000_001)
                if len(data) > 4_000_000:
                    raise ZaratamoReadError(f"Source exceeds response bound: {canonical}")
                return data.decode(response.headers.get_content_charset() or "utf-8", errors="replace")

        pages: list[str] = []
        try:
            index_xml = get(SITEMAP)
            sitemap_list = sitemap_pages(index_xml)
            if not sitemap_list:
                raise ValueError("Official sitemap index did not expose sitemap pages")
        except Exception as exc:  # noqa: BLE001
            raise ZaratamoReadError(f"Could not read official sitemap index {SITEMAP}: {exc}") from exc

        archive_urls: list[str] = []
        for sitemap_url in sitemap_list:
            try:
                archive_urls.extend(archived_notice_urls(get(sitemap_url)))
            except Exception:  # noqa: BLE001 - preserve partial data and report it
                truncated = True
        for url in (TABLON_INDEX, board_url.rstrip("/") + "/", *CATEGORY_PAGES, *dict.fromkeys(archive_urls), BANDOS):
            if url in pages:
                continue
            pages.append(url)

        by_id: dict[str, dict[str, Any]] = {}
        for url in pages:
            try:
                html = get(url)
                if url == BANDOS:
                    rows = parse_bandos_page(html, url)
                elif NOTICE_PATH.fullmatch(urlsplit(url).path):
                    rows = [parse_notice_page(html, url)]
                else:
                    page_text = _clean(html).lower()
                    if url == TABLON_INDEX and "tablón de anuncios" not in page_text:
                        raise ValueError(f"Official top-level notice list changed: {url}")
                    if url.rstrip("/") == board_url.rstrip("/") and "últimos anuncios" not in page_text:
                        raise ValueError(f"Official municipal board listing changed: {url}")
                    if url in CATEGORY_PAGES and "ayuntamiento" not in page_text:
                        raise ValueError(f"Official municipal notice category changed: {url}")
                    # The board and category pages expose notice detail links;
                    # archive pages above supply expired/older records.
                    rows = []
                    links = _links(html, url)
                    for _, target in links:
                        if urlsplit(target).hostname == "www.zaratamo.eus" and NOTICE_PATH.fullmatch(urlsplit(target).path):
                            if target not in pages:
                                pages.append(target)
                for row in rows:
                    by_id.setdefault(row["id"], row)
            except Exception:  # noqa: BLE001 - accessible rows remain useful
                truncated = True
        if not by_id:
            raise ZaratamoReadError(f"Official municipal notice sources returned no parseable records: {board_url}")
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=max(0, len(visited) - 1),
            truncated=truncated,
        )

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
