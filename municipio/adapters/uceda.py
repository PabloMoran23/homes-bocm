"""Read Uceda's official Gestiona board and paginated municipal publications."""
from __future__ import annotations

import hashlib
import re
import time
import unicodedata
import urllib.request
from datetime import date
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board
from municipio.http import fetch_text

ACTUALIDAD_URL = "https://aytouceda.es/actualidad/"
ACTUALIDAD_HOST = "aytouceda.es"
USER_AGENT = "homes-municipio-uceda/1.0"
MAX_ARCHIVE_PAGES = 30
MAX_ARTICLES = 600
_DMY = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def _iso(value: str | None) -> str | None:
    match = _DMY.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _text(node) -> str:
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)) if node else ""


def _category(article) -> str | None:
    values = []
    for css_class in article.get("class", []):
        if css_class.startswith("category-"):
            value = css_class.removeprefix("category-").replace("-", " ").strip()
            if value:
                values.append(value)
    return ", ".join(dict.fromkeys(values)) or None


def _parse_archive(html: str, archive_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for card in soup.select("article"):
        title_link = card.select_one(".elementor-post__title a[href], h2 a[href], h3 a[href]")
        if title_link is None:
            continue
        source_url = urljoin(archive_url, title_link["href"]).split("#", 1)[0]
        parsed = urlparse(source_url)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != ACTUALIDAD_HOST:
            continue
        title = _text(title_link)
        if not title:
            continue
        card_date = _text(card.select_one(".elementor-post-date, time, .entry-date"))
        rows.append({
            "id": "uceda-web-" + hashlib.sha256(source_url.encode("utf-8")).hexdigest()[:24],
            "fuente": "web_municipal_actualidad",
            "origen_fuente": "web_municipal_actualidad",
            "sede": ACTUALIDAD_HOST,
            "url": source_url,
            "titulo": title,
            "fecha_publicacion": _iso(card_date),
            "categoria": _category(card),
            "descripcion": _text(card.select_one(".elementor-post__excerpt, .entry-summary")) or None,
            "pagina_lista": archive_url,
        })

    next_url = None
    for link in soup.select(".pagination a[href], .nav-links a[href], a.page-numbers[href]"):
        label = _text(link).lower()
        if "siguiente" in label or label in {"next", "›", "»"}:
            candidate = urljoin(archive_url, link["href"])
            if urlparse(candidate).hostname == ACTUALIDAD_HOST:
                next_url = candidate
            break
    return rows, next_url


def _details(html: str, row: dict, article_url: str) -> None:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".elementor-widget-theme-post-content, .entry-content, article .elementor-post__text")
    if content:
        description = _text(content)
        if description:
            row["descripcion"] = description
        attachments = []
        seen = set()
        for link in content.select("a[href]"):
            target = urljoin(article_url, link["href"]).split("#", 1)[0]
            parsed = urlparse(target)
            if parsed.hostname not in {ACTUALIDAD_HOST, "www." + ACTUALIDAD_HOST}:
                continue
            if target == article_url or target in seen:
                continue
            seen.add(target)
            label = _text(link)
            path = parsed.path.lower()
            if re.search(r"\.(?:pdf|docx?|xlsx?|odt|zip)$", path) or "descargar" in label.lower():
                attachments.append({"titulo": label or target.rsplit("/", 1)[-1], "url": target})
        if attachments:
            row["adjuntos"] = attachments

    explicit_date = soup.select_one("time.meta-date.published, time[datetime], meta[property='article:published_time']")
    if explicit_date:
        raw_date = explicit_date.get("datetime") or explicit_date.get("content") or _text(explicit_date)
        parsed_date = _iso(raw_date) or (raw_date[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", raw_date) else None)
        if parsed_date:
            row["fecha_publicacion"] = parsed_date


def _deduplicate(rows: list[dict]) -> list[dict]:
    """Deduplicate source IDs and exact title/date mirrors across the two feeds."""
    by_id: dict[str, dict] = {}
    by_notice: dict[tuple[str, str], str] = {}
    for row in rows:
        title = unicodedata.normalize("NFKD", str(row.get("titulo") or "").casefold())
        title = "".join(char for char in title if not unicodedata.combining(char))
        title = re.sub(r"[^a-z0-9]+", " ", title).strip()
        published = str(row.get("fecha_publicacion") or "")
        signature = (title, published) if title and published else None
        existing_id = row.get("id")
        duplicate_id = existing_id if existing_id in by_id else (by_notice.get(signature) if signature else None)
        if duplicate_id is None:
            by_id[existing_id] = dict(row)
            if signature:
                by_notice[signature] = existing_id
            continue

        current = by_id[duplicate_id]
        source_urls = list(dict.fromkeys([*(current.get("urls_fuente") or [current.get("url")]), row.get("url")]))
        current["urls_fuente"] = [url for url in source_urls if url]
        attachments = [*(current.get("adjuntos") or []), *(row.get("adjuntos") or [])]
        if attachments:
            deduped = {item.get("url"): item for item in attachments if item.get("url")}
            current["adjuntos"] = list(deduped.values())
        for key, value in row.items():
            if key not in current or current[key] in (None, "", []):
                current[key] = value
            elif key == "descripcion" and len(str(value or "")) > len(str(current[key] or "")):
                current[key] = value
    return list(by_id.values())


def read_actualidad(
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = MAX_ARCHIVE_PAGES,
    max_articles: int = MAX_ARTICLES,
) -> tuple[list[dict], int, int, bool]:
    """Read every page and linked article in the official Actualidad archive."""
    if fetch is None:
        def fetch(url: str) -> str:
            return fetch_text(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=30)

    next_url: str | None = ACTUALIDAD_URL
    seen_pages: set[str] = set()
    by_id: dict[str, dict] = {}
    truncated = False
    page_count = 0
    while next_url and page_count < max_pages and len(by_id) < max_articles:
        canonical = next_url.split("#", 1)[0]
        if canonical in seen_pages:
            truncated = True
            break
        seen_pages.add(canonical)
        try:
            time.sleep(0.1)
            body = fetch(canonical)
        except Exception:  # noqa: BLE001 - keep other accessible source rows
            truncated = True
            break
        page_count += 1
        rows, following = _parse_archive(body, canonical)
        if not rows and page_count == 1:
            truncated = True
        for row in rows:
            by_id.setdefault(row["id"], row)
        next_url = following

    if next_url:
        truncated = True

    detail_count = 0
    for row in list(by_id.values()):
        if detail_count >= max_articles:
            truncated = True
            break
        try:
            time.sleep(0.1)
            detail = fetch(row["url"])
            _details(detail, row, row["url"])
            detail_count += 1
        except Exception:  # noqa: BLE001 - an incomplete detail page is a coverage gap
            truncated = True
    return list(by_id.values()), page_count, detail_count, truncated


class UcedaAyuntamientoAdapter(AyuntamientoAdapter):
    @staticmethod
    def _write_empty(path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "ok", "count": 0, "disabled": True}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        anuncios = []
        truncations = False
        clicks = 0
        try:
            board = read_board(board_url)
            anuncios.extend(board.anuncios)
            clicks += board.clicks
            truncations |= board.truncated
        except Exception:  # noqa: BLE001 - still capture official municipal mirror
            truncations = True

        posts, archive_pages, _detail_pages, posts_truncated = read_actualidad()
        anuncios.extend(posts)
        clicks += max(0, archive_pages - 1)
        truncations |= posts_truncated

        return BoardResult(board_url=board_url, anuncios=_deduplicate(anuncios), clicks=clicks, truncated=truncations)
