"""Capture Sabiote's official notice board and its municipal website mirror."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


ARCHIVE_URL = "https://sabiote.com/categoria/tablon-de-anuncios/"
SITE_HOST = "sabiote.com"
USER_AGENT = "homes-municipio-sabiote/1.0 (public municipal notice capture)"


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        pass
    months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
              "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
              "octubre": 10, "noviembre": 11, "diciembre": 12}
    match = re.search(r"(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", value, re.I)
    if match and match.group(2).lower() in months:
        try:
            return datetime(int(match.group(3)), months[match.group(2).lower()], int(match.group(1))).date().isoformat()
        except ValueError:
            return None
    return None


def parse_archive_page(source: str, archive_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one official WordPress category page, retaining every listed post."""
    soup = BeautifulSoup(source, "html.parser")
    posts: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in soup.select(".post-item"):
        link = item.select_one(".post-title a[href]")
        if not link:
            continue
        url = urljoin(archive_url, link["href"]).split("#", 1)[0]
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != SITE_HOST:
            continue
        title = link.get_text(" ", strip=True)
        if not title or url in seen:
            continue
        seen.add(url)
        date_el = item.select_one("time[datetime]")
        if date_el is None:
            date_el = item.select_one(".post-date")
        date = _iso_date(date_el.get("datetime") if date_el else None)
        posts.append({"url": url, "titulo": title, "fecha_publicacion": date})
    next_link = None
    for link in soup.select("a[href]"):
        label = " ".join(link.get_text(" ", strip=True).lower().split())
        rel = link.get("rel") or []
        classes = link.get("class") or []
        if "next" in rel or "next" in classes or label in {"siguiente", "next", "→", "›"}:
            candidate = urljoin(archive_url, link["href"])
            if urlparse(candidate).hostname == SITE_HOST and "/categoria/tablon-de-anuncios/" in urlparse(candidate).path:
                next_link = candidate
                break
    # WordPress theme paginators may expose numbered pages rather than rel=next.
    if not next_link:
        current = urlparse(archive_url).path.rstrip("/")
        current_n = int(current.rsplit("/", 1)[-1]) if current.rsplit("/", 1)[-1].isdigit() else 1
        candidates = []
        for link in soup.select(".page-number[href], .page-numbers[href]"):
            candidate = urljoin(archive_url, link["href"])
            last = urlparse(candidate).path.rstrip("/").rsplit("/", 1)[-1]
            if last.isdigit() and int(last) > current_n:
                candidates.append((int(last), candidate))
        if candidates:
            next_link = min(candidates)[1]
    return posts, next_link


def parse_post(source: str, post_url: str, listed: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(source, "html.parser")
    title_el = soup.select_one(".entry-title")
    title = title_el.get_text(" ", strip=True) if title_el else listed["titulo"]
    meta = soup.select_one(".entry-meta")
    date_el = soup.select_one(".entry-content time[datetime], time[datetime]")
    date = _iso_date(date_el.get("datetime") if date_el else None)
    if not date and meta:
        date = _iso_date(meta.get_text(" ", strip=True))
    content = soup.select_one(".entry-content")
    description = " ".join(content.stripped_strings) if content else ""
    attachments: list[dict[str, str]] = []
    if content:
        for link in content.select("a[href]"):
            target = urljoin(post_url, link["href"])
            parsed = urlparse(target)
            if parsed.hostname == SITE_HOST and ("/wp-content/uploads/" in parsed.path or ".pdf" in parsed.path.lower()):
                attachments.append({"titulo": link.get_text(" ", strip=True) or Path(parsed.path).name, "url": target})
    categories = []
    for link in soup.select(".cat-links a, .entry-category a, a[rel~='tag']"):
        value = link.get_text(" ", strip=True)
        if value and value not in categories:
            categories.append(value)
    identity = hashlib.sha256(post_url.encode("utf-8")).hexdigest()[:24]
    record: dict[str, Any] = {
        "id": f"sabiote-web-{identity}", "fuente": "web_municipal_tablon", "sede": SITE_HOST,
        "url": post_url, "titulo": title, "fecha_publicacion": date or listed.get("fecha_publicacion"),
        "descripcion": description or None, "categoria": ", ".join(categories) if categories else None,
        "adjuntos": attachments, "listado_url": listed.get("listado_url"),
    }
    return record


class SabioteAyuntamientoAdapter(AyuntamientoAdapter):
    """Union of Gestiona's active board and all pages of the official web archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.last_capture: dict[str, Any] = {}

    @staticmethod
    def _fetch(url: str, timeout: int = 30) -> str:
        response = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != SITE_HOST:
            raise ValueError(f"Unexpected redirect outside official municipal site: {response.url}")
        return response.text

    @staticmethod
    def _fetch_json(url: str, timeout: int = 30) -> tuple[Any, dict[str, str]]:
        response = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        response.raise_for_status()
        if urlparse(response.url).hostname != SITE_HOST:
            raise ValueError(f"Unexpected API redirect outside official municipal site: {response.url}")
        return response.json(), {key.lower(): value for key, value in response.headers.items()}

    @staticmethod
    def _api_post(post: dict[str, Any], category_names: dict[int, str]) -> dict[str, Any]:
        url = str(post.get("link") or "")
        if urlparse(url).hostname != SITE_HOST:
            raise ValueError(f"Unexpected post URL from municipal API: {url}")
        title = BeautifulSoup(post.get("title", {}).get("rendered", ""), "html.parser").get_text(" ", strip=True)
        content_soup = BeautifulSoup(post.get("content", {}).get("rendered", ""), "html.parser")
        description = " ".join(content_soup.stripped_strings)
        attachments = []
        for link in content_soup.select("a[href]"):
            target = urljoin(url, link["href"])
            parsed = urlparse(target)
            if parsed.hostname == SITE_HOST and ("/wp-content/uploads/" in parsed.path or ".pdf" in parsed.path.lower()):
                attachments.append({"titulo": link.get_text(" ", strip=True) or Path(parsed.path).name, "url": target})
        categories = [category_names[cid] for cid in post.get("categories", []) if cid in category_names]
        date = _iso_date(post.get("date") or post.get("date_gmt"))
        return {
            "id": f"sabiote-web-{hashlib.sha256(url.encode('utf-8')).hexdigest()[:24]}",
            "fuente": "web_municipal_tablon", "sede": SITE_HOST, "url": url, "titulo": title,
            "fecha_publicacion": date, "descripcion": description or None,
            "categoria": ", ".join(categories) if categories else None, "adjuntos": attachments,
            "expediente": None, "procedimiento": None,
        }

    def read_anuncios(self, board_url: str) -> BoardResult:
        board_error = None
        try:
            board = read_board(board_url, delay_s=0.25)
        except Exception as exc:
            board_error = f"{type(exc).__name__}: {exc}"
            # Continue with the municipal mirror and mark the union incomplete.
            board = BoardResult(board_url=board_url, anuncios=[], clicks=0, truncated=True)
        # A confirmed empty Gestiona board is complete; the municipal WordPress
        # category is its separate public archive and is always traversed.
        rows: dict[str, dict[str, Any]] = {row["id"]: row for row in board.anuncios}
        page_url: str | None = ARCHIVE_URL
        visited: set[str] = set()
        pages = 0
        truncated = board.truncated
        archive_listed: dict[str, dict[str, Any]] = {}
        while page_url:
            canonical = page_url.split("#", 1)[0]
            if canonical in visited:
                truncated = True
                break
            if pages >= 100:
                truncated = True
                break
            visited.add(canonical)
            pages += 1
            try:
                listing_html = self._fetch(canonical)
            except Exception:
                truncated = True
                break
            listed, next_url = parse_archive_page(listing_html, canonical)
            for item in listed:
                item["listado_url"] = canonical
                archive_listed[item["url"]] = item
            page_url = next_url
        # WordPress exposes its official public archive as a REST collection.
        # Bulk pages avoid one request per notice while keeping the HTML archive
        # pagination above as the completeness cross-check.
        try:
            categories, _ = self._fetch_json("https://sabiote.com/wp-json/wp/v2/categories?slug=tablon-de-anuncios")
            category = next((item for item in categories if item.get("slug") == "tablon-de-anuncios"), None)
            if not category:
                raise ValueError("The municipal notice archive category was not returned by the public API")
            category_id = int(category["id"])
            expected_posts = int(category.get("count", 0))
            category_names = {category_id: str(category.get("name") or "Tablón de anuncios")}
            api_post_count = 0
            for cat_page in range(1, 100):
                api_url = f"https://sabiote.com/wp-json/wp/v2/posts?categories={category_id}&per_page=100&page={cat_page}"
                posts, headers = self._fetch_json(api_url)
                if not isinstance(posts, list):
                    raise ValueError("Unexpected public posts API response")
                api_post_count += len(posts)
                # The category-specific relation is authoritative; other post
                # category IDs are retained when their names are returned.
                other_ids = sorted({int(cid) for post in posts for cid in post.get("categories", []) if int(cid) != category_id})
                if other_ids:
                    extra, _ = self._fetch_json("https://sabiote.com/wp-json/wp/v2/categories?include=" + ",".join(map(str, other_ids)) + "&per_page=100")
                    for item in extra:
                        category_names[int(item["id"])] = str(item.get("name") or "")
                for post in posts:
                    row = self._api_post(post, category_names)
                    row["listado_url"] = archive_listed.get(row["url"], {}).get("listado_url")
                    rows.setdefault(row["id"], row)
                total_pages = int(headers.get("x-wp-totalpages", "1"))
                if cat_page >= total_pages:
                    break
            else:
                truncated = True
            if api_post_count != expected_posts:
                truncated = True
            if archive_listed and not set(archive_listed).issubset({row.get("url") for row in rows.values()}):
                truncated = True
        except Exception:
            truncated = True
            # Keep list-level notices if the bulk enrichment endpoint fails.
            for item in archive_listed.values():
                key = "sabiote-web-" + hashlib.sha256(item["url"].encode("utf-8")).hexdigest()[:24]
                rows.setdefault(key, {"id": key, "fuente": "web_municipal_tablon", "sede": SITE_HOST,
                                      "url": item["url"], "titulo": item["titulo"],
                                      "fecha_publicacion": item.get("fecha_publicacion"),
                                      "listado_url": item.get("listado_url")})
        self.last_capture = {"archive_pages": sorted(visited), "archive_page_count": pages,
                             "archive_posts": len(rows) - len(board.anuncios), "truncated": truncated,
                             "board_error": board_error}
        return BoardResult(board_url=board_url, anuncios=list(rows.values()),
                           clicks=board.clicks + pages, truncated=truncated)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)
