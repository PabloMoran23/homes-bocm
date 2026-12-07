"""San Sadurniño planning page and official Gestiona notice board."""
from __future__ import annotations

import hashlib
import http.cookiejar
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://sansadurnino.gal/pxom/"
TRANSPARENCY_ROOT = "https://sansadurnino.sedelectronica.gal/transparency/797524e2-a60d-4605-8c76-039db7304d18/"
_TRANSPARENCY_FOLDER = re.compile(
    r'<a\b(?=[^>]*\bclass="[^"]*\bexp\b[^"]*")[^>]*>(.*?)</a>', re.I | re.S
)
_ONCLICK = re.compile(r'onclick="[^"]*?wicketAjaxGet\(\s*[\'\"]([^\'\"]+)', re.I | re.S)
_PREVIEW_LINK = re.compile(
    r'<a\b[^>]*href="([^"]*/preview-document/([0-9a-f-]{36})[^\"]*)"[^>]*>(.*?)</a>', re.I | re.S
)
_MORE_RESULTS = re.compile(r'class="more_results"', re.I)
_MORE_ACTION = re.compile(r'<div class="more_results".*?wicketAjaxGet\(\s*[\'\"]([^\'\"]+)', re.I | re.S)
_TAG = re.compile(r"<[^>]+>")
AVISOS_ARCHIVE = "https://sansadurnino.gal/category/avisos/"
_ARTICLE = re.compile(r"<article\b([^>]*)>(.*?)</article>", re.I | re.S)
_ARTICLE_ID = re.compile(r"\bpost-(\d+)\b")
_ARTICLE_TITLE = re.compile(r'<h2\b[^>]*>\s*<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.I | re.S)
_ARTICLE_TIME = re.compile(r'<time\b[^>]*datetime="([^"]+)"[^>]*>(.*?)</time>', re.I | re.S)
_ARCHIVE_NEXT = re.compile(r'<a\b[^>]*class="[^"]*\bnext\b[^"]*page-numbers[^"]*"[^>]*href="([^"]+)"', re.I)


def _plain(fragment: str) -> str:
    import html
    return " ".join(html.unescape(_TAG.sub(" ", fragment)).split())


def _folder_entries(page: str) -> list[tuple[str, str]]:
    entries = []
    for match in _TRANSPARENCY_FOLDER.finditer(page):
        markup = match.group(0)
        onclick = _ONCLICK.search(markup)
        label = _plain(match.group(1))
        # Wicket appends a visible count; preserve the published folder title.
        label = re.sub(r"\s*\(\s*\d+\s*\)\s*$", "", label).strip()
        if onclick and label:
            entries.append((label, onclick.group(1)))
    return entries


def parse_transparency_page(page: str, page_url: str, path: tuple[str, ...]) -> list[dict[str, Any]]:
    """Parse direct document rows from a public personnel archive folder."""
    rows = []
    for match in _PREVIEW_LINK.finditer(page):
        target = urljoin(page_url, match.group(1))
        host = urlparse(target).hostname
        if host != "sansadurnino.sedelectronica.gal":
            continue
        doc_id = match.group(2).lower()
        title = _plain(match.group(3))
        if not title:
            continue
        rows.append({
            "id": f"san-sadurnino-transparency-{doc_id}",
            "fuente": "gestiona_transparency",
            "sede": host,
            "documento_id": doc_id,
            "url": target,
            "titulo": title,
            "categoria": next((part for part in path if re.search(r"1\.7\.[24]\.", part)),
                               "Portal de Transparencia / Personal"),
            "descripcion": " / ".join(path),
            "url_listado": page_url,
        })
    return rows


def parse_municipal_notices(page: str, page_url: str) -> list[dict[str, Any]]:
    """Parse every post in the official municipal Avisos archive page."""
    rows = []
    for article in _ARTICLE.finditer(page):
        post_id = _ARTICLE_ID.search(article.group(1))
        title_match = _ARTICLE_TITLE.search(article.group(2))
        if not post_id or not title_match:
            continue
        target = urljoin(page_url, title_match.group(1))
        if urlparse(target).hostname != "sansadurnino.gal":
            continue
        time_match = _ARTICLE_TIME.search(article.group(2))
        date = None
        if time_match:
            candidate = time_match.group(1)[:10]
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", candidate):
                date = candidate
        excerpt_match = re.search(r'<div class="excerpt"[^>]*>(.*?)</div>', article.group(2), re.I | re.S)
        description = _plain(excerpt_match.group(1)) if excerpt_match else None
        record = {
            "id": f"san-sadurnino-web-aviso-{post_id.group(1)}",
            "fuente": "web_municipal_avisos",
            "municipio_slug": "san-sadurnino",
            "url": target,
            "titulo": _plain(title_match.group(2)),
            "categoria": "Avisos",
            "url_listado": page_url,
        }
        if date:
            record["fecha_publicacion"] = date
        if description:
            record["descripcion"] = description
        rows.append(record)
    return rows


def read_municipal_notices(*, fetch=None, max_pages: int = 100) -> tuple[list[dict[str, Any]], int, bool]:
    """Read all pages exposed by the official WordPress Avisos archive."""
    def default_fetch(url: str) -> str:
        request = Request(url, headers={"User-Agent": "homes-municipio-san-sadurnino/1.0"})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.url).hostname != "sansadurnino.gal":
                raise ValueError("Unexpected redirect away from the municipal Avisos archive")
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Municipal Avisos archive page exceeds bounded response size")
            return raw.decode(response.headers.get_content_charset() or "utf-8")

    fetch_page = fetch or default_fetch
    rows: dict[str, dict[str, Any]] = {}
    seen_pages: set[str] = set()
    page_url = AVISOS_ARCHIVE
    pages = 0
    truncated = False
    while page_url:
        if page_url in seen_pages or pages >= max_pages:
            truncated = True
            break
        seen_pages.add(page_url)
        try:
            page = fetch_page(page_url)
        except Exception:
            truncated = True
            break
        pages += 1
        for row in parse_municipal_notices(page, page_url):
            rows.setdefault(row["id"], row)
        next_page = _ARCHIVE_NEXT.search(page)
        page_url = urljoin(page_url, next_page.group(1)) if next_page else ""
    if not rows:
        truncated = True
    return list(rows.values()), pages, truncated


def _read_transparency_archive(*, max_pages: int = 100) -> tuple[list[dict[str, Any]], int, int, bool]:
    """Walk only the municipality's declared employment archive folders."""
    opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def get(url: str) -> tuple[str, Any]:
        request = Request(url, headers={"User-Agent": "homes-municipio-san-sadurnino/1.0"})
        with opener.open(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Transparency archive page exceeds bounded response size")
            return body.decode(response.headers.get_content_charset() or "utf-8"), response

    rows: dict[str, dict[str, Any]] = {}
    pages = 0
    clicks = 0
    truncated = False
    visited: set[str] = set()

    def walk(page_url: str, path: tuple[str, ...], *, root: bool = False) -> None:
        nonlocal pages, clicks, truncated
        if page_url in visited:
            return
        if pages >= max_pages:
            truncated = True
            return
        visited.add(page_url)
        try:
            page, _ = get(page_url)
            pages += 1
        except Exception:
            truncated = True
            return
        # Expand Wicket's «Máis» page control before walking folders. Its XML
        # response contains newly appended rows and the next pager state.
        contents = [page]
        current = page
        while True:
            more = _MORE_ACTION.search(current)
            if not more:
                break
            if pages >= max_pages:
                truncated = True
                break
            try:
                action_url = urljoin(page_url, more.group(1))
                request = Request(action_url, headers={
                    "User-Agent": "homes-municipio-san-sadurnino/1.0",
                    "Wicket-Ajax": "true",
                    "Wicket-Ajax-BaseURL": urlparse(page_url).path.lstrip("/"),
                    "Accept": "text/xml",
                })
                with opener.open(request, timeout=30) as response:
                    current = response.read(2_000_000).decode("utf-8", "replace")
                clicks += 1
                pages += 1
                if "<ajax-response" not in current:
                    truncated = True
                    break
                contents.append(current)
            except Exception:
                truncated = True
                break

        # This hierarchy is separate from the primary board; select only its
        # published employment offer and selection-notice archives.
        folders: list[tuple[str, str]] = []
        for content in contents:
            for row in parse_transparency_page(content, page_url, path):
                rows.setdefault(row["id"], row)
            folders.extend(_folder_entries(content))
        for label, action in folders:
            if root and not re.search(r"1\.7\.[24]\.", label, re.I):
                continue
            if not root and not re.search(r"1\.7\.[24]\.", " / ".join(path), re.I):
                continue
            try:
                action_url = urljoin(page_url, action)
                request = Request(action_url, headers={
                    "User-Agent": "homes-municipio-san-sadurnino/1.0",
                    "Wicket-Ajax": "true",
                    "Wicket-Ajax-BaseURL": urlparse(page_url).path.lstrip("/"),
                    "Accept": "text/xml",
                })
                with opener.open(request, timeout=30) as response:
                    location = response.headers.get("Ajax-Location")
                    response.read(2_000_000)
                clicks += 1
                if not location:
                    truncated = True
                    continue
                child_url = urljoin(page_url, location)
                walk(child_url, path + (label,))
            except Exception:
                truncated = True

    walk(TRANSPARENCY_ROOT, ("Portal de Transparencia / Personal",), root=True)
    return list(rows.values()), pages, clicks, truncated


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self.links: list[tuple[str, str]] = []
        self._anchor_href: str | None = None
        self._anchor_text: list[str] = []

    def handle_data(self, data: str) -> None:
        if data.strip():
            clean = " ".join(data.split())
            self.text.append(clean)
            if self._anchor_href is not None:
                self._anchor_text.append(clean)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            values = dict(attrs)
            href = values.get("href")
            if href:
                self._anchor_href = href
                self._anchor_text = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor_href is not None:
            self.links.append((" ".join(self._anchor_text), self._anchor_href))
            self._anchor_href = None
            self._anchor_text = []


def parse_projects(page: str) -> list[dict[str, Any]]:
    """Return the explicitly described PXOM process; never infer coordinates."""
    parsed = _Page()
    parsed.feed(page)
    text = " ".join(parsed.text)
    required = (
        "Planeamento urbanístico", "Plan Xeral de Ordenación Municipal",
        "7 de novembro 2015", "1 de febreiro de 2016",
        "aprobación provisional", "Normas Subsidiarias de Planeamento",
    )
    if any(fragment.casefold() not in text.casefold() for fragment in required):
        raise ValueError("Municipal planning page no longer exposes the verified PXOM record")
    dog_url = next((href for title, href in parsed.links if title.startswith("DOG do 30 de novembro")), None)
    siotuga_docs = []
    seen = set()
    for _, href in parsed.links:
        parsed_url = urlparse(href)
        if (parsed_url.hostname or "").lower() != "siotuga.xunta.gal" or "/documents/" not in parsed_url.path:
            continue
        if href not in seen:
            seen.add(href)
            siotuga_docs.append({"url": href})
    nsp_id = "san-sadurnino-plan-" + hashlib.sha256(b"15076|NSP|1992-03-23").hexdigest()[:16]
    pxom_id = "san-sadurnino-plan-" + hashlib.sha256(b"15076|PXOM|2015-11-07").hexdigest()[:16]
    common = {
        "municipio": "San Sadurniño",
        "codigo_ine": "15076",
        "url": PLANNING_URL,
        "source": "ayuntamiento",
        "origen": "planeamiento_municipal",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría enlazada al expediente de planeamiento",
    }
    return [{
        **common,
        "id": nsp_id,
        "titulo": "Normas Subsidiarias de Planeamento de San Sadurniño",
        "tipo": "planeamiento_urbanistico",
        "fase": "Vigente",
        "fecha": None,
        "fecha_acuerdo": "1992-03-23",
        "url_documento": "https://siotuga.xunta.gal/siotuga/urb",
        "documentos": siotuga_docs,
        "descripcion": "La ficha municipal identifica las Normas Subsidiarias aprobadas el 23 de marzo de 1992 como el planeamiento aplicable mientras no se complete la tramitación del PXOM.",
    }, {
        **common,
        "id": pxom_id,
        "municipio": "San Sadurniño",
        "codigo_ine": "15076",
        "titulo": "Plan Xeral de Ordenación Municipal (PXOM) de San Sadurniño",
        "tipo": "planeamiento_urbanistico",
        "fase": "Aprobación inicial; pendiente de informes sectoriais para aprobación provisional",
        "fecha": None,
        "fecha_acuerdo": "2015-11-07",
        "fecha_publicacion": "2015-11-30",
        "fecha_fin_exposicion": "2016-02-01",
        "url_documento": dog_url,
        "documentos": [],
        "descripcion": (
            "La ficha municipal indica que el PXOM permanece pendiente de informes "
            "sectoriales de Augas de Galicia para continuar su tramitación. El "
            "planeamiento aplicable mientras tanto son las Normas Subsidiarias "
            "aprobadas el 23 de marzo de 1992."
        ),
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría enlazada al expediente de planeamiento",
    }]


class SanSadurninoAdapter(AyuntamientoAdapter):
    """Use shared Gestiona notices and the official municipal planning page."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        try:
            mirror_rows, _mirror_pages, mirror_clicks, mirror_truncated = _read_transparency_archive()
        except Exception:
            mirror_rows, _mirror_pages, mirror_clicks, mirror_truncated = [], 0, 0, True
        try:
            website_rows, website_pages, website_truncated = read_municipal_notices()
        except Exception:
            website_rows, website_pages, website_truncated = [], 0, True
        for row in board.anuncios:
            row.setdefault("origen_fuente", "gestiona_board")
        for row in mirror_rows:
            row.setdefault("origen_fuente", "gestiona_transparency")
        for row in website_rows:
            row.setdefault("origen_fuente", "web_municipal_avisos")
        by_url = {row.get("url"): row for row in board.anuncios if row.get("url")}
        for row in mirror_rows:
            by_url.setdefault(row.get("url"), row)
        for row in website_rows:
            by_url.setdefault(row.get("url"), row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_url.values()),
            clicks=board.clicks + mirror_clicks + max(0, website_pages - 1),
            truncated=board.truncated or mirror_truncated or website_truncated,
        )

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={"User-Agent": "homes-municipio-san-sadurnino/1.0"})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.url).hostname != "sansadurnino.gal":
                raise ValueError("Unexpected redirect away from the municipal planning page")
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Municipal planning page exceeds bounded response size")
            rows = parse_projects(raw.decode(response.headers.get_content_charset() or "utf-8"))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
