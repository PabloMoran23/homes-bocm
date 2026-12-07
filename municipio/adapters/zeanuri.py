"""Read Zeanuri's public municipal notice board and its linked archive pages."""
from __future__ import annotations

import hashlib
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from html import unescape
from typing import Any
from urllib.parse import urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

HOST = "www.zeanuri.eus"
ROOT = f"https://{HOST}"
BOARD_ROOT = f"{ROOT}/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/"
SITEMAP = f"{ROOT}/sitemap.xml"
LIST_PAGES = (
    "ultimos-anuncios.aspx",
    "Personal.aspx",
    "Padron.aspx",
    "Otros.aspx",
    "Otras.aspx",
    "Organos.aspx",
    "Ordenanzas.aspx",
    "Actividades.aspx",
    "Presupuestos.aspx",
)
MAX_SITEMAP_URLS = 500
_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_DATE_RANGE = re.compile(r"(\d{1,2}/\d{1,2}/\d{4})\s*[-–]\s*(\d{1,2}/\d{1,2}/\d{4})")


def _canonical(url: str) -> str:
    p = urlsplit(url)
    host = (p.hostname or "").lower()
    if p.port and p.port not in (80, 443):
        host += f":{p.port}"
    return urlunsplit((p.scheme.lower(), host, p.path, p.query, ""))


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    m = _DMY.search(value)
    if not m:
        return None
    try:
        d, mth, y = (int(x) for x in m.groups())
        return date(y, mth, d).isoformat()
    except ValueError:
        return None


def _fetch(url: str, *, timeout: float = 35, max_bytes: int = 3_000_000) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "homes-municipio-zeanuri/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        body = response.read(max_bytes + 1)
        if len(body) > max_bytes:
            raise ValueError(f"respuesta supera {max_bytes} bytes: {url}")
        return body


def _sitemap_urls(fetch=_fetch) -> tuple[list[str], bool]:
    root = ET.fromstring(fetch(SITEMAP))
    locs = [_canonical(node.text or "") for node in root.iter() if node.tag.rsplit("}", 1)[-1] == "loc"]
    capped = len(locs) >= MAX_SITEMAP_URLS
    if root.tag.rsplit("}", 1)[-1] == "sitemapindex":
        nested: list[str] = []
        capped = False
        for loc in locs:
            nested_root = ET.fromstring(fetch(loc))
            page_locs = [_canonical(n.text or "") for n in nested_root.iter()
                         if n.tag.rsplit("}", 1)[-1] == "loc"]
            capped = capped or len(page_locs) >= MAX_SITEMAP_URLS
            nested.extend(page_locs)
        locs = nested
    return list(dict.fromkeys(locs)), capped


def _inside_board(url: str) -> bool:
    p = urlsplit(url)
    return (p.scheme in ("http", "https") and p.hostname == HOST
            and p.path.startswith("/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/"))


def _is_notice_url(url: str) -> bool:
    return _inside_board(url) and bool(re.search(r"/\d{8}-anuncio-[^/]+\.aspx$", url, re.I))


def _listing_notices(page: str, page_url: str) -> tuple[list[str], list[str]]:
    soup = BeautifulSoup(page, "html.parser")
    notices: list[str] = []
    for link in soup.select("a.CSPTituloAnuncioTablon[href]"):
        target = _canonical(urljoin(page_url, unescape(link["href"])))
        if _is_notice_url(target):
            notices.append(target)
    next_pages = []
    for link in soup.select("a[href]"):
        target = _canonical(urljoin(page_url, unescape(link["href"])))
        if _inside_board(target) and ("PageFirstRow=" in target or "page=" in target.lower()):
            next_pages.append(target)
    return list(dict.fromkeys(notices)), list(dict.fromkeys(next_pages))


def parse_notice(page: str, source_url: str) -> dict[str, Any]:
    """Parse one publicly exposed board record without deriving undocumented dates."""
    soup = BeautifulSoup(page, "html.parser")
    main = soup.select_one("#main-content") or soup
    title = ""
    h1 = main.find("h1")
    if h1:
        title = h1.get_text(" ", strip=True)
    if not title:
        page_title = soup.title.get_text(" ", strip=True) if soup.title else ""
        title = re.sub(r"^Ayuntamiento de Zeanuri\s*-\s*", "", page_title).strip()
    if not title or "sede electrónica" in title.lower():
        raise ValueError(f"la página no contiene un anuncio reconocible: {source_url}")

    text = " ".join(re.sub(r"[\u200b-\u200f\ufeff]", "", main.get_text(" ", strip=True)).split())
    category_match = re.search(r"Categoría:\s*(.*?)\s*Tiempo de vigencia:", text, re.I)
    sender_match = re.search(r"Remitente:\s*(.*?)\s*Categoría:", text, re.I)
    range_match = _DATE_RANGE.search(text)
    attachments: list[dict[str, str]] = []
    for link in main.select("a[href]"):
        href = _canonical(urljoin(source_url, unescape(link["href"])))
        path = urlsplit(href).path.lower()
        if (urlsplit(href).hostname == HOST
                and (path.startswith("/tablondocumentos/") or path.startswith("/tablonfirmas/"))
                and "/forms/" not in path):
            label = " ".join(link.get_text(" ", strip=True).split())
            item = {"titulo": label or href.rsplit("/", 1)[-1], "url": href}
            if item not in attachments:
                attachments.append(item)
    file_title = next((a["titulo"] for a in attachments if "/tablondocumentos/" in a["url"].lower()), None)

    desc = ""
    content = main.select_one(".CSPTablonLabelDesc .ms-rtestate-field")
    if content:
        desc = " ".join(re.sub(r"[\u200b-\u200f\ufeff]", "", content.get_text(" ", strip=True)).split())
    identity = _canonical(source_url)
    rec: dict[str, Any] = {
        "id": "zeanuri-tablero-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
        "titulo": title,
        "url": identity,
        "fuente_url": identity,
        "fuente_oficial": "tablon_municipal_zeanuri",
        "remitente": sender_match.group(1).strip() if sender_match else None,
        "categoria": category_match.group(1).strip() if category_match else None,
        "fecha_publicacion": None,
        "fecha_inicio_vigencia": _iso(range_match.group(1)) if range_match else None,
        "fecha_fin_vigencia": _iso(range_match.group(2)) if range_match else None,
        "expediente": None,
        "procedimiento": None,
        "descripcion": desc or None,
        "url_documento": next((a["url"] for a in attachments if "/tablondocumentos/" in a["url"].lower()), None),
        "documento": file_title,
        "adjuntos": attachments,
    }
    return rec


class ZeanuriAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or ROOT)

    def read_anuncios(self, board_url: str) -> BoardResult:
        if _canonical(board_url) != _canonical(BOARD_ROOT + "ultimos-anuncios.aspx"):
            raise ValueError(f"URL del tablón de Zeanuri no reconocida: {board_url}")
        visited: set[str] = set()
        notice_urls: dict[str, None] = {}
        truncated = False
        list_queue = [BOARD_ROOT + name for name in LIST_PAGES]
        try:
            sitemap, capped = _sitemap_urls()
            truncated = capped
            for url in sitemap:
                canonical = _canonical(url)
                if _is_notice_url(canonical):
                    notice_urls.setdefault(canonical, None)
        except Exception:
            truncated = True

        # Current notices live in separate official board categories. Follow any
        # advertised view pagination until exhausted; deduplicate by canonical URL.
        seen_lists: set[str] = set()
        while list_queue:
            page_url = _canonical(list_queue.pop(0))
            if page_url in seen_lists:
                truncated = True
                continue
            seen_lists.add(page_url)
            visited.add(page_url)
            try:
                body = _fetch(page_url).decode("utf-8", "replace")
                found, next_pages = _listing_notices(body, page_url)
                for url in found:
                    notice_urls.setdefault(url, None)
                for url in next_pages:
                    if url not in seen_lists:
                        list_queue.append(url)
            except Exception:
                truncated = True

        records: dict[str, dict[str, Any]] = {}
        for url in notice_urls:
            visited.add(url)
            try:
                page = _fetch(url).decode("utf-8", "replace")
                rec = parse_notice(page, url)
                records.setdefault(rec["id"], rec)
            except Exception:
                truncated = True
        return BoardResult(
            board_url=_canonical(board_url),
            anuncios=list(records.values()),
            clicks=len(visited),
            truncated=truncated,
        )

    @staticmethod
    def _write_empty(path) -> dict[str, Any]:
        from pathlib import Path
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified planning project/licence feed"}

    def backfill_proyectos(self, out_jsonl):
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
