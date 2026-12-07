"""Lectores oficiales del tablón y del proceso de planeamiento de Busturia."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://www.busturia.eus"
ETABLON_INDEX = BASE + "/es-ES/Ayuntamiento/tablonanuncios/Paginas/default.aspx"
PGOU_INDEX = BASE + "/es-ES/Servicios/Urbanismo/PGOU/Paginas/default.aspx"
PGOU_DOCUMENTATION = BASE + "/es-ES/Servicios/Urbanismo/PGOU/Paginas/documentacion-del-pgou.aspx"
PGOU_DIAGNOSIS = BASE + "/es-ES/Servicios/Urbanismo/PGOU/Paginas/fase-1-estudios-previos-o-diagnostico.aspx"
PGOU_PARTICIPATION = BASE + "/es-ES/Servicios/Urbanismo/PGOU/Paginas/participacion-ciudadana.aspx"
USER_AGENT = "homes-municipio-busturia/1.0 (public municipal records)"
TIMEOUT = 30
MAX_PAGES = 100

_D_M_Y = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_D_M_Y_DASH = re.compile(r"(?<!\d)(\d{1,2})-(\d{1,2})-(\d{4})(?!\d)")
_Y_M_D = re.compile(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)")
_DATE_PATH = re.compile(r"(?:anuncios?[-_]?)(20\d{2})", re.I)


def _iso_dates(text: str) -> list[str]:
    """Return dates explicitly rendered in a source label or validity field."""
    found: list[str] = []
    for match in _D_M_Y.finditer(text):
        day, month, year = map(int, match.groups())
        try:
            found.append(date(year, month, day).isoformat())
        except ValueError:
            continue
    for match in _D_M_Y_DASH.finditer(text):
        day, month, year = map(int, match.groups())
        try:
            found.append(date(year, month, day).isoformat())
        except ValueError:
            continue
    for match in _Y_M_D.finditer(text):
        year, month, day = map(int, match.groups())
        try:
            found.append(date(year, month, day).isoformat())
        except ValueError:
            continue
    return found


def _clean(text: str) -> str:
    text = (text or "").replace("\u200b", "").replace("\ufeff", "")
    return re.sub(r"\s+", " ", text).strip()


def _stable_id(identity: str) -> str:
    return "busturia-anuncio-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]


def _host_is_official(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.hostname in {"www.busturia.eus", "busturia.eus"}


def _canonical(url: str) -> str:
    parsed = urlparse(url)
    return urlunparse((parsed.scheme, parsed.netloc.lower(), parsed.path, "", "", ""))


def _crawl_key(url: str) -> str:
    """Keep page query parameters because the official lists paginate with ?page=N."""
    parsed = urlparse(url)
    params = [(key, value) for key, values in parse_qs(parsed.query).items() for value in values]
    params = [(key, value) for key, value in params if not (key == "page" and value == "1")]
    query = urlencode(sorted(params))
    return urlunparse((parsed.scheme, parsed.netloc.lower(), parsed.path, "", query, ""))


def _parse_legacy_page(html: str, page_url: str) -> tuple[list[dict], list[str]]:
    """Parse an annual archive page and return PDF notices plus next pages."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for anchor in soup.select("table.linkitem a[href]"):
        target = urljoin(page_url, anchor.get("href", ""))
        if not _host_is_official(target) or not urlparse(target).path.lower().endswith(".pdf"):
            continue
        label = _clean(anchor.get("title") or anchor.get_text(" ", strip=True))
        label = re.sub(r"^Abrir en una nueva ventana:\s*", "", label, flags=re.I)
        title = re.sub(r"\s*\(PDF[^)]*\)\s*$", "", label, flags=re.I).strip()
        if not title:
            continue
        dates = _iso_dates(label)
        rows.append({
            "fuente": "Busturia: archivo municipal de anuncios",
            "url": target,
            "titulo": title,
            "fecha_mencionada": dates[0] if dates else None,
            "fecha_publicacion": None,
            "adjuntos": [{"titulo": title, "url": target}],
            "archivo_url": page_url,
        })
    next_pages = []
    for anchor in soup.select("a[href]"):
        label = _clean(anchor.get_text(" ", strip=True))
        target = urljoin(page_url, anchor.get("href", ""))
        if label in {">", "Siguiente", "Next"} and _is_legacy_archive(target):
            next_pages.append(target)
    return rows, next_pages


def _is_legacy_archive(url: str) -> bool:
    p = urlparse(url)
    return _host_is_official(url) and "/Ayuntamiento/Tablon-Anuncios/Paginas/" in p.path


def _parse_category_page(html: str, page_url: str) -> tuple[list[dict], list[str], list[str]]:
    """Parse all municipal e-tablon entries on one page, with metadata."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for block in soup.select(".princiNews .CSPItemStyleContentContainer"):
        title_anchor = block.select_one("a.CSPTituloAnuncioTablon[href]")
        if not title_anchor:
            continue
        title = _clean(title_anchor.get_text(" ", strip=True))
        detail_url = urljoin(page_url, title_anchor["href"])
        if not _host_is_official(detail_url):
            continue
        category = None
        sender = None
        description = None
        start = end = None
        for node in block.select(".CSPItemStyleGroup"):
            text = _clean(node.get_text(" ", strip=True))
            lower = text.lower()
            if lower.startswith("remitente:"):
                sender = _clean(text.split(":", 1)[1])
            elif lower.startswith("categoría:") or lower.startswith("categoria:"):
                category = _clean(text.split(":", 1)[1])
            elif "tiempo de vigencia" in lower:
                dates = _iso_dates(text)
                if dates:
                    start = dates[0]
                    end = dates[1] if len(dates) > 1 else None
        attachment_links = []
        for a in block.select("a[href]"):
            target = urljoin(page_url, a["href"])
            if target == detail_url or not _host_is_official(target):
                continue
            if urlparse(target).path.lower().endswith((".pdf", ".doc", ".docx", ".xls", ".xlsx", ".zip")):
                attachment_links.append({"titulo": _clean(a.get_text(" ", strip=True)), "url": target})
        identity = _canonical(detail_url)
        rows.append({
            "fuente": "Busturia: tablón electrónico municipal",
            "url": detail_url,
            "titulo": title,
            "remitente": sender,
            "categoria": category,
            "fecha_inicio_exposicion": start,
            "fecha_publicacion": None,
            "fecha_fin": end,
            "descripcion": description,
            "adjuntos": attachment_links,
            "tablon_url": page_url,
            "_identity": identity,
        })
    next_pages = []
    for a in soup.select("a[href]"):
        label = _clean(a.get_text(" ", strip=True))
        target = urljoin(page_url, a.get("href", ""))
        if label in {">", "Siguiente", "Next"} and _is_category_list(target):
            next_pages.append(target)
    category_pages = []
    for a in soup.select("a[href]"):
        target = urljoin(page_url, a.get("href", ""))
        if _is_category_list(target) and not parse_qs(urlparse(target).query).get("page"):
            category_pages.append(target)
    return rows, next_pages, category_pages


def _parse_detail_page(html: str, page_url: str) -> list[dict]:
    """Return every public file exposed by a municipal notice detail page."""
    soup = BeautifulSoup(html, "html.parser")
    main = soup.find(id="main-content") or soup
    files = {}
    for a in main.select("a[href]"):
        target = urljoin(page_url, a["href"])
        if not _host_is_official(target):
            continue
        path = urlparse(target).path.lower()
        if path.endswith((".pdf", ".doc", ".docx", ".xls", ".xlsx", ".zip")):
            files.setdefault(_canonical(target), {"titulo": _clean(a.get_text(" ", strip=True)), "url": target})
    return list(files.values())


def _is_category_list(url: str) -> bool:
    p = urlparse(url)
    if not _host_is_official(url) or "/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/" not in p.path:
        return False
    # Detail pages share the same directory as the lists; do not enqueue each
    # individual notice as though it were another category listing.
    basename = p.path.rsplit("/", 1)[-1]
    if re.match(r"^20\d{6}-anuncio-\d+\.aspx$", basename, re.I):
        return False
    # The explicitly third-party notice collection is outside the municipal board.
    return basename.lower() != "anuncios-otras.aspx"


def _entry_key(row: dict) -> str:
    identity = row.get("_identity") or _canonical(row["url"])
    return _stable_id(identity)


def _normalize_record(row: dict) -> dict:
    result = {k: v for k, v in row.items() if not k.startswith("_")}
    result["id"] = _entry_key(row)
    return result


class BusturiaAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the municipality's current electronic board and public archives."""

    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or BASE)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def _get(self, url: str) -> str:
        if not _host_is_official(url):
            raise ValueError(f"URL outside Busturia official host: {url}")
        response = self.session.get(url, timeout=TIMEOUT)
        response.raise_for_status()
        if not _host_is_official(response.url):
            raise ValueError(f"Unexpected redirect outside Busturia: {response.url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        if not _host_is_official(board_url):
            raise ValueError("El tablón debe estar alojado en el dominio oficial de Busturia")
        found: dict[str, dict] = {}
        visited: set[str] = set()
        truncated = False
        clicks = 0

        # Current annual PDFs and the linked year-by-year public archive.
        legacy_html = self._get(board_url)
        rows, _ = _parse_legacy_page(legacy_html, board_url)
        for row in rows:
            key = _canonical(row["url"])
            found.setdefault(key, row)
        archive_urls = []
        soup = BeautifulSoup(legacy_html, "html.parser")
        for a in soup.select("a[href]"):
            target = urljoin(board_url, a["href"])
            if _is_legacy_archive(target):
                archive_urls.append(target)

        queue = list(dict.fromkeys(archive_urls))
        queue_seen: set[str] = set()
        while queue:
            url = queue.pop(0)
            key_url = _crawl_key(url)
            if key_url in queue_seen:
                continue
            if clicks >= MAX_PAGES:
                truncated = True
                break
            queue_seen.add(key_url)
            try:
                page = self._get(url)
            except Exception:
                truncated = True
                continue
            clicks += 1
            page_rows, next_pages = _parse_legacy_page(page, url)
            for row in page_rows:
                found.setdefault(_canonical(row["url"]), row)
            archive_soup = BeautifulSoup(page, "html.parser")
            linked_archives = [
                urljoin(url, anchor.get("href", ""))
                for anchor in archive_soup.select("a[href]")
                if _is_legacy_archive(urljoin(url, anchor.get("href", "")))
                and not parse_qs(urlparse(urljoin(url, anchor.get("href", ""))).query).get("page")
            ]
            for next_url in next_pages + linked_archives:
                if _crawl_key(next_url) == key_url:
                    continue
                if _crawl_key(next_url) in queue_seen:
                    # A link from an archive page back to an already visited
                    # index is ordinary navigation; a pagination loop is a gap.
                    if next_url in next_pages:
                        truncated = True
                elif next_url not in queue:
                    queue.append(next_url)

        # Current electronic board: discover municipal lists from its index,
        # follow each list's pagination, and preserve the detail/document URLs.
        category_index_html = self._get(ETABLON_INDEX)
        _, _, categories = _parse_category_page(category_index_html, ETABLON_INDEX)
        category_queue = list(dict.fromkeys(categories))
        category_seen: set[str] = set()
        detail_records: dict[str, dict] = {}
        while category_queue:
            url = category_queue.pop(0)
            key_url = _crawl_key(url)
            if key_url in category_seen:
                continue
            if clicks >= MAX_PAGES:
                truncated = True
                break
            category_seen.add(key_url)
            try:
                page = self._get(url)
            except Exception:
                truncated = True
                continue
            clicks += 1
            page_rows, next_pages, more_categories = _parse_category_page(page, url)
            for row in page_rows:
                # The detail URL identifies a single notice across category pages.
                record_key = _canonical(row["url"])
                found.setdefault(record_key, row)
                detail_records.setdefault(record_key, found[record_key])
            for next_url in next_pages:
                if _crawl_key(next_url) in category_seen:
                    truncated = True
                elif next_url not in category_queue:
                    category_queue.append(next_url)
            for next_url in more_categories:
                if _crawl_key(next_url) not in category_seen and next_url not in category_queue:
                    category_queue.append(next_url)

        # Detail pages may expose signature attestations or additional files
        # alongside the primary edict listed on the category page.
        for detail_url, row in detail_records.items():
            if clicks >= MAX_PAGES:
                truncated = True
                break
            try:
                detail = self._get(detail_url)
            except Exception:
                truncated = True
                continue
            clicks += 1
            attachments = {item["url"]: item for item in row.get("adjuntos", [])}
            for item in _parse_detail_page(detail, detail_url):
                attachments.setdefault(item["url"], item)
            row["adjuntos"] = list(attachments.values())

        normalized = [_normalize_record(row) for row in found.values()]
        return BoardResult(board_url=board_url, anuncios=normalized, clicks=clicks, truncated=truncated)

    @staticmethod
    def parse_planning_pages(pages: dict[str, str]) -> list[dict]:
        """Create a current PGOU project record from its official document index."""
        documents = {}
        descriptions = []
        for page_url, content in pages.items():
            soup = BeautifulSoup(content, "html.parser")
            main = soup.find(id="main-content") or soup
            for p in main.select("p"):
                text = _clean(p.get_text(" ", strip=True))
                if text:
                    descriptions.append(text)
            for a in main.select("a[href]"):
                url = urljoin(page_url, a["href"])
                if _host_is_official(url) and urlparse(url).path.lower().endswith((".pdf", ".doc", ".docx", ".zip")):
                    documents.setdefault(_canonical(url), {"titulo": _clean(a.get_text(" ", strip=True)), "url": url})
        if not documents:
            raise ValueError("El índice oficial de PGOU ya no expone documentos verificables")
        identity = "Busturia|PGOU|" + "|".join(sorted(documents))
        return [{
            "id": "busturia-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "municipio": "Busturia",
            "codigo_ine": "48021",
            "titulo": "Revisión del Plan General de Ordenación Urbana de Busturia (PGOU)",
            "tipo": "planeamiento_urbanistico",
            "url": PGOU_INDEX,
            "source": "ayuntamiento",
            "origen": "documentacion_oficial_PGOU",
            "fecha": None,
            "fecha_publicacion": None,
            "documentos": list(documents.values()),
            "descripcion": " ".join(dict.fromkeys(descriptions)) or None,
            "publication_ready": False,
            "geometry_status": "No se publica geometría vinculada en el índice consultado",
        }]

    def backfill_proyectos(self, out_jsonl: Path):
        index = self._get(PGOU_INDEX)
        pages = {PGOU_INDEX: index}
        # These are the official PGOU process pages exposed by the municipal
        # sitemap; the legacy landing page does not link all of them directly.
        for url in (PGOU_DOCUMENTATION, PGOU_DIAGNOSIS, PGOU_PARTICIPATION):
            pages[url] = self._get(url)
        for page_url, content in list(pages.items()):
            soup = BeautifulSoup(content, "html.parser")
            for a in soup.select("a[href]"):
                url = urljoin(page_url, a["href"])
                if _host_is_official(url) and "/Servicios/Urbanismo/PGOU/Paginas/" in urlparse(url).path and urlparse(url).path.lower().endswith(".aspx"):
                    if _canonical(url) not in {_canonical(x) for x in pages}:
                        pages[url] = self._get(url)
        rows = self.parse_planning_pages(pages)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PGOU_INDEX, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
