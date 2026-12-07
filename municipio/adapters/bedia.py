"""Read Bedia's official municipal notice board and published planning phases."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://www.bedia.biz"
SITEMAP = BASE + "/sitemap.xml"
PLANNING_PAGES = (
    BASE + "/es-ES/Ayuntamiento/Departamentos/Paginas/fase-aprobacion-inicial-urbanismo.aspx",
    BASE + "/es-ES/Ayuntamiento/Departamentos/Paginas/fase-aprobacion-provisional-urbanismo.aspx",
)
LIST_PAGES = (
    "/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/default.aspx",
    "/es-ES/Tramites/tablonanuncios/Paginas/default.aspx",
    "/es-ES/Tramites/tablonanuncios/Paginas/ultimos-anuncios.aspx",
    "/es-ES/Tramites/tablonanuncios/Paginas/secretaria.aspx",
    "/es-ES/Tramites/tablonanuncios/Paginas/hacienda.aspx",
    "/es-ES/Tramites/tablonanuncios/Paginas/rrh-empleo-formacion.aspx",
    "/es-ES/Tramites/tablonanuncios/Paginas/area-sociocultural-euskera.aspx",
    "/es-ES/Tramites/tablonanuncios/Paginas/urbanismo-obras-servicios-medio-ambiente.aspx",
    "/es-ES/Tramites/tablonanuncios/Paginas/participacion-ciudadana.aspx",
    "/es-ES/Tramites/tablonanuncios/Paginas/alcaldia.aspx",
    "/eu-ES/Izapideak/tablonanuncios/ayuntamiento/Orriak/default.aspx",
    "/eu-ES/Izapideak/tablonanuncios/Orriak/default.aspx",
    "/eu-ES/Izapideak/tablonanuncios/Orriak/ultimos-anuncios.aspx",
    "/eu-ES/Izapideak/tablonanuncios/Orriak/secretaria.aspx",
    "/eu-ES/Izapideak/tablonanuncios/Orriak/hacienda.aspx",
    "/eu-ES/Izapideak/tablonanuncios/Orriak/rrh-empleo-formacion.aspx",
    "/eu-ES/Izapideak/tablonanuncios/Orriak/area-sociocultural-euskera.aspx",
    "/eu-ES/Izapideak/tablonanuncios/Orriak/urbanismo-obras-servicios-medio-ambiente.aspx",
    "/eu-ES/Izapideak/tablonanuncios/Orriak/participacion-ciudadana.aspx",
    "/eu-ES/Izapideak/tablonanuncios/Orriak/alcaldia.aspx",
)
_NOTICE_PATH = re.compile(r"^/(?:es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas|eu-ES/Izapideak/tablonanuncios/ayuntamiento/Orriak)/(\d{8}[^/]*\.aspx)$", re.I)
_DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
_BASQUE_DATE = re.compile(r"(?<!\d)(\d{4})/(\d{1,2})/(\d{1,2})(?!\d)")
_VALIDITY = re.compile(r"(?:Tiempo de vigencia|Indarraldia):\s*(.*?)\s*-\s*(\d{1,2}/\d{1,2}/\d{4}|\d{4}/\d{1,2}/\d{1,2}|\s*)", re.I | re.S)


def _request(url: str, *, timeout: float = 35) -> str:
    request = Request(url, headers={"User-Agent": "homes-municipio-bedia/1.0"})
    with urlopen(request, timeout=timeout) as response:
        if urlparse(response.geturl()).hostname != "www.bedia.biz":
            raise ValueError(f"Unexpected source redirect: {response.geturl()}")
        data = response.read(5_000_001)
        if len(data) > 5_000_000:
            raise ValueError(f"Source page too large: {url}")
        return data.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def _sitemap_urls(xml: str) -> tuple[list[str], list[str]]:
    """Return page URLs and nested sitemap URLs, supporting sitemap pagination."""
    root = ElementTree.fromstring(xml.lstrip("\ufeff"))
    kind = root.tag.rsplit("}", 1)[-1].lower()
    locs = [node.text.strip() for node in root.iter() if node.tag.rsplit("}", 1)[-1] == "loc" and node.text]
    return ([], locs) if kind == "sitemapindex" else (locs, [])


def _iso(value: str) -> str | None:
    match = _DATE.search(value)
    if match:
        day, month, year = (int(x) for x in match.groups())
    else:
        match = _ISO_DATE.search(value)
        if match:
            year, month, day = (int(x) for x in match.groups())
        else:
            match = _BASQUE_DATE.search(value)
            if not match:
                return None
            year, month, day = (int(x) for x in match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _clean(text: str) -> str:
    return " ".join(text.split())


def parse_notice(html: str, url: str) -> dict[str, Any]:
    """Parse one official notice detail page, retaining its original metadata."""
    soup = BeautifulSoup(html, "html.parser")
    title = ""
    title_node = None
    for selector in ("h3.ms-WPTitle", ".ms-webpart-titleText", "#DeltaPlaceHolderPageTitleInTitleArea", "h1"):
        node = soup.select_one(selector)
        if node and _clean(node.get_text(" ", strip=True)):
            title = _clean(node.get_text(" ", strip=True))
            title_node = node
            break
    body = _clean(soup.get_text(" ", strip=True))
    if not title:
        candidates = [
            _clean(node.get_text(" ", strip=True)) for node in soup.select("h2, h3")
            if _clean(node.get_text(" ", strip=True)) and "tablon" not in node.get_text(" ", strip=True).lower()
        ]
        title = candidates[-1] if candidates else ""
    if not title or not re.search(r"(?:Categoría|Kategoria):", body, re.I):
        raise ValueError(f"Not a published municipal notice detail: {url}")

    category = None
    match = re.search(r"(?:Categoría|Kategoria):\s*(.+?)(?=\s+(?:Tiempo de vigencia|Indarraldia):|\s+(?:Edicto o anuncio|Ediktu edo iragarkia):)", body, re.I)
    if match:
        category = _clean(match.group(1))
    sender = None
    match = re.search(r"(?:Remitente|Igorlea):\s*(.+?)(?=\s+(?:Categoría|Kategoria):|\s+(?:Tiempo de vigencia|Indarraldia):)", body, re.I)
    if match:
        sender = _clean(match.group(1))
    validity = _VALIDITY.search(body)
    start_date = _iso(validity.group(1)) if validity else None
    end_date = _iso(validity.group(2)) if validity else None
    attachments: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        label = _clean(anchor.get_text(" ", strip=True))
        target = urljoin(url, anchor["href"])
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != "www.bedia.biz":
            continue
        if "/TablonDocumentos/" not in parsed.path or "/Forms/" in parsed.path:
            continue
        attachments.setdefault(target, {"titulo": label or parsed.path.rsplit("/", 1)[-1], "url": target})

    key = urlparse(url).path.rsplit("/", 1)[-1].lower()
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:20]
    content_zone = title_node.find_parent(class_="AspNet-WebPartZone-Vertical") if title_node else None
    description = _clean(content_zone.get_text(" ", strip=True)) if content_zone else body
    for phrase in ("Seleccione archivo:", "Ficheros disponibles:", "Detalle de publicación", "Hautatu fitxategia", "Fitxategi erabilgarria", "Argitalpen xehetasuna"):
        description = description.split(phrase, 1)[0]
    description = _clean(description)
    return {
        "id": "bedia-notice-" + digest,
        "fuente": "ayuntamiento_bedia",
        "sede": "www.bedia.biz",
        "url": url,
        "titulo": title,
        "fecha_publicacion": start_date,
        "fecha_fin": end_date,
        "categoria": category,
        "remitente": sender,
        "descripcion": description,
        "procedimiento": None,
        "expediente": None,
        "adjuntos": list(attachments.values()),
    }


def _notice_links(html: str, page_url: str) -> set[str]:
    soup = BeautifulSoup(html, "html.parser")
    found = set()
    for anchor in soup.select("a[href]"):
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.hostname == "www.bedia.biz" and _NOTICE_PATH.match(parsed.path):
            found.add(target.split("#", 1)[0])
    return found


class BediaAyuntamientoAdapter(AyuntamientoAdapter):
    """All municipal notice categories, their exposed archive and PGOU phases."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or BASE)

    def read_anuncios(self, board_url: str) -> BoardResult:
        visited: set[str] = set()
        truncated = False
        notices: dict[str, dict[str, Any]] = {}
        failures: list[str] = []
        # Official bulletin landing pages cover every listed subject; archived
        # detail pages are independently linked from the public site sitemap.
        list_urls = {urljoin(BASE, path) for path in LIST_PAGES}
        detail_urls: set[str] = set()
        for page_url in sorted(list_urls):
            try:
                page = _request(page_url)
                visited.add(page_url)
                detail_urls.update(_notice_links(page, page_url))
            except Exception as exc:
                truncated = True
                failures.append(f"{page_url}: {type(exc).__name__}: {exc}")

        try:
            _, sitemap_urls = _sitemap_urls(_request(SITEMAP))
            visited.add(SITEMAP)
            sitemap_queue = list(sitemap_urls)
            seen_sitemaps: set[str] = set()
            while sitemap_queue:
                sitemap_url = sitemap_queue.pop(0)
                if sitemap_url in seen_sitemaps:
                    truncated = True
                    continue
                seen_sitemaps.add(sitemap_url)
                try:
                    page_urls, nested = _sitemap_urls(_request(sitemap_url))
                    visited.add(sitemap_url)
                    sitemap_queue.extend(url for url in nested if url not in seen_sitemaps)
                    for target in page_urls:
                        target = target.replace(":443/", "/")
                        parsed = urlparse(target)
                        if parsed.hostname == "www.bedia.biz" and _NOTICE_PATH.match(parsed.path):
                            detail_urls.add(target)
                except Exception as exc:
                    truncated = True
                    failures.append(f"{sitemap_url}: {type(exc).__name__}: {exc}")
        except Exception:
            truncated = True

        if not detail_urls:
            truncated = True
        # The Spanish and Basque paths are language mirrors of the same official
        # notice. Prefer Spanish where both expose the same dated notice slug.
        detail_by_slug: dict[str, str] = {}
        for target in sorted(detail_urls):
            slug = urlparse(target).path.rsplit("/", 1)[-1].lower()
            current = detail_by_slug.get(slug)
            if current is None or "/es-ES/" in target:
                detail_by_slug[slug] = target
        for page_url in sorted(detail_by_slug.values()):
            if page_url in visited:
                continue
            try:
                record = parse_notice(_request(page_url), page_url)
                visited.add(page_url)
                notices.setdefault(record["id"], record)
            except Exception as exc:
                truncated = True
                failures.append(f"{page_url}: {type(exc).__name__}: {exc}")
        self.last_pages_visited = sorted(visited)
        self.last_failures = failures
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=max(0, len(visited) - 1), truncated=truncated)

    @staticmethod
    def parse_projects_page(html: str, url: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        title_node = soup.select_one("h3.ms-WPTitle") or soup.select_one("#DeltaPlaceHolderPageTitleInTitleArea") or soup.select_one("h1")
        if not title_node:
            raise ValueError(f"Planning phase has no title: {url}")
        title = _clean(title_node.get_text(" ", strip=True))
        content_zone = title_node.find_parent(class_="AspNet-WebPartZone-Vertical")
        text = _clean(content_zone.get_text(" ", strip=True)) if content_zone else _clean(soup.get_text(" ", strip=True))
        if not any(term in title.lower() for term in ("aprobación inicial", "aprobación provisional")):
            raise ValueError(f"Unexpected planning phase title: {title}")
        links = []
        for anchor in soup.select("a[href]"):
            label = _clean(anchor.get_text(" ", strip=True))
            target = urljoin(url, anchor["href"])
            if urlparse(target).hostname == "www.bedia.biz" and ".pdf" in urlparse(target).path.lower():
                links.append({"titulo": label or urlparse(target).path.rsplit("/", 1)[-1], "url": target})
        digest = hashlib.sha256(url.encode()).hexdigest()[:16]
        phase = "aprobación inicial" if "inicial" in title.lower() else "aprobación provisional"
        published = re.search(r"(?:fecha de publicación|publicado el):\s*(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
        dated = _iso(published.group(1)) if published else None
        return [{
            "id": "bedia-proy-" + digest,
            "municipio": "Bedia",
            "codigo_ine": "48092",
            "titulo": "Plan General de Ordenación Urbana de Bedia — " + phase,
            "tipo": "planeamiento_urbanistico",
            "fase": phase,
            "fecha": None,
            "fecha_publicacion": dated,
            "url": url,
            "url_documento": links[0]["url"] if links else None,
            "documentos": links,
            "source": "ayuntamiento",
            "origen": "inventario_fases_pgou",
            "descripcion": text,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se publica geometría vinculada al expediente.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = []
        for page_url in PLANNING_PAGES:
            rows.extend(self.parse_projects_page(_request(page_url), page_url))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_PAGES, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
