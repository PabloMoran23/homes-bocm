"""Capture the official Lominchar notice board and its municipal archive."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_BASE = "https://www.ayuntamiento-de-lominchar.es"
ARCHIVE_URL = MUNICIPAL_BASE + "/ayuntamiento/administracion-y-gestion/tablon-de-anuncios"
AVISOS_URL = MUNICIPAL_BASE + "/ayuntamiento/avisos"
USER_AGENT = "homes-municipio-lominchar/1.0"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
DATE_RE = re.compile(r"Publicado:\s*(\d{1,2})\s+([A-Za-zÁÉÍÓÚáéíóú]+)\s+(\d{4})", re.I)
ARCHIVE_PATH = "/ayuntamiento/administracion-y-gestion/tablon-de-anuncios"


def _iso_date(text: str) -> str | None:
    match = DATE_RE.search(text or "")
    if not match:
        return None
    day, month, year = match.groups()
    number = MONTHS.get(month.lower())
    if number is None:
        return None
    try:
        return date(int(year), number, int(day)).isoformat()
    except ValueError:
        return None


def _archive_page(html: str, page_url: str, category_path: str = ARCHIVE_PATH) -> tuple[list[dict], str | None, bool]:
    """Return article cards, next archive page and whether the list is verified."""
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select(".com-content-category-blog__item")
    records: list[dict] = []
    for card in cards:
        heading = card.select_one("h1 a[href], h2 a[href], h3 a[href]")
        if heading is None:
            heading = next((a for a in card.select("a[href]")
                            if urlparse(urljoin(page_url, a.get("href", ""))).path.startswith(category_path + "/")), None)
        if heading is None:
            continue
        article_url = urljoin(page_url, heading.get("href", ""))
        if urlparse(article_url).hostname != urlparse(MUNICIPAL_BASE).hostname:
            continue
        if not urlparse(article_url).path.startswith(category_path + "/"):
            continue
        title = heading.get_text(" ", strip=True)
        if not title:
            continue
        text = card.get_text(" ", strip=True)
        attachments = [urljoin(page_url, a["href"]) for a in card.select("a[href]")
                       if a.get_text(" ", strip=True).lower() in {"descargar documento", "ver documento"}]
        category_match = re.search(r"Categor[ií]a:\s*(.*?)(?:\s+Publicado:|$)", text, re.I)
        records.append({
            "titulo": title,
            "url": article_url,
            "fecha_publicacion": _iso_date(text),
            "categoria": category_match.group(1).strip() if category_match else None,
            "descripcion": text,
            "adjuntos": list(dict.fromkeys(attachments)),
        })

    starts: list[tuple[int, str]] = []
    current = int(parse_qs(urlparse(page_url).query).get("start", ["0"])[0])
    for anchor in soup.select("a[href]"):
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.path != category_path:
            continue
        values = parse_qs(parsed.query).get("start")
        if not values:
            continue
        try:
            offset = int(values[0])
        except ValueError:
            continue
        if offset > current:
            starts.append((offset, target))
    next_page = min(starts)[1] if starts else None
    # A recognized archive page can be empty, but a missing expected list wrapper
    # means the source response changed or was replaced by an access-denied page.
    verified = bool(cards) or bool(soup.select_one(".com-content-category-blog, .com-content-category-blog__items"))
    return records, next_page, verified


def _detail(html: str, article_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    article = soup.select_one(".com-content-article__body") or soup.select_one(".com-content-article") or soup.select_one(".item-page")
    if article is None:
        raise ValueError(f"Municipal article body missing: {article_url}")
    info = soup.select_one(".article-info")
    info_text = info.get_text(" ", strip=True) if info else article.get_text(" ", strip=True)
    published = _iso_date(info_text)
    category_match = re.search(r"Categor[ií]a:\s*(.*?)(?:\s+Publicado:|$)", info_text, re.I)
    category = category_match.group(1).strip() if category_match else None
    description = article.get_text(" ", strip=True)
    attachments = []
    for anchor in article.select("a[href]"):
        href = urljoin(article_url, anchor["href"])
        if urlparse(href).scheme in {"http", "https"} and urlparse(href).hostname == urlparse(MUNICIPAL_BASE).hostname:
            label = anchor.get_text(" ", strip=True).lower()
            if label in {"descargar documento", "ver documento"} or re.search(r"\.(pdf|docx?|xlsx?|jpe?g|png)(?:$|\?)", urlparse(href).path, re.I):
                attachments.append(href)
    return {"fecha_publicacion": published, "categoria": category, "descripcion": description,
            "adjuntos": list(dict.fromkeys(attachments))}


class LomincharAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the Gestiona board and all pages of the official municipal archive."""

    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def _get(self, url: str) -> str:
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(url).hostname:
            raise ValueError(f"Unexpected redirect: {url} -> {response.url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: dict[str, dict] = {}
        truncated = False
        pages = 0
        # Use the shared Gestiona reader so Wicket pagination and its confirmed
        # empty-state semantics remain identical to other Gestiona municipalities.
        try:
            board = read_board(board_url)
            pages += board.clicks + 1
            truncated = truncated or board.truncated
            for record in board.anuncios:
                record["source_url"] = record.get("url")
                rows.setdefault(record["id"], record)
        except Exception:
            truncated = True

        article_urls: dict[str, dict] = {}
        for feed_url, category_path, feed_name in (
            (ARCHIVE_URL, ARCHIVE_PATH, "tablon_municipal"),
            (AVISOS_URL, "/ayuntamiento/avisos", "avisos_municipales"),
        ):
            page_url = feed_url
            seen_pages: set[str] = set()
            for _ in range(100):
                if page_url in seen_pages:
                    truncated = True
                    break
                seen_pages.add(page_url)
                try:
                    content = self._get(page_url)
                    pages += 1
                except Exception:
                    truncated = True
                    break
                cards, next_page, verified = _archive_page(content, page_url, category_path)
                if not verified:
                    truncated = True
                    break
                for record in cards:
                    existing = article_urls.get(record["url"])
                    if existing is None:
                        record["lista_url"] = feed_url
                        record["feed"] = feed_name
                        article_urls[record["url"]] = record
                    elif feed_name not in existing.get("feeds", [existing.get("feed")]):
                        existing.setdefault("feeds", [existing.get("feed")]).append(feed_name)
                if next_page is None:
                    break
                page_url = next_page
            else:
                truncated = True

        for article_url, summary in article_urls.items():
            record = dict(summary)
            try:
                detail = _detail(self._get(article_url), article_url)
                pages += 1
                record["descripcion"] = detail["descripcion"] or record["descripcion"]
                record["fecha_publicacion"] = detail["fecha_publicacion"] or record["fecha_publicacion"]
                record["categoria"] = detail["categoria"] or record.get("categoria")
                record["adjuntos"] = list(dict.fromkeys(record["adjuntos"] + detail["adjuntos"]))
            except Exception:
                # The archive card remains useful evidence; the inaccessible detail
                # page is still a documented coverage gap.
                truncated = True
            identity = "lominchar-board-" + hashlib.sha256(article_url.encode("utf-8")).hexdigest()[:24]
            record.update({
                "id": identity,
                "fuente": "tablon_municipal",
                "sede": urlparse(article_url).hostname,
                "documento_id": urlparse(article_url).path.rstrip("/").split("/")[-1],
                "source_url": article_url,
                "procedimiento": None,
                "expediente": None,
            })
            rows[identity] = record

        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _write_empty(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "publication_ready": False, "coverage": "disabled"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)

