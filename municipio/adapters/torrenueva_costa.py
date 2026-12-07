"""Public municipal notice board and WordPress archive for Torrenueva Costa."""

from __future__ import annotations

import hashlib
import html
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


WEB_BOARD_URL = "https://www.torrenuevacosta.org/tablon-de-anuncios/"
ARCHIVE_URL = "https://www.torrenuevacosta.org/category/tablon-de-anuncios/"
API_ROOT = "https://www.torrenuevacosta.org/wp-json/wp/v2"
HOST = "www.torrenuevacosta.org"
USER_AGENT = "homes-municipio-torrenueva-costa/1.0"
MAX_ARCHIVE_PAGES = 100


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return None


def _visible_text(fragment: str) -> str:
    soup = BeautifulSoup(fragment or "", "html.parser")
    return re.sub(r"\s+", " ", html.unescape(soup.get_text(" ", strip=True))).strip()


def _safe_url(url: str, base: str) -> str | None:
    absolute = urljoin(base, html.unescape(url.strip()))
    parsed = urlparse(absolute)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    return absolute


def _attachments(content_html: str, post_url: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(content_html or "", "html.parser")
    found: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        url = _safe_url(anchor.get("href", ""), post_url)
        if not url:
            continue
        label = anchor.get_text(" ", strip=True)
        # Links in the body are source-provided attachments or supporting material.
        found.setdefault(url, {"titulo": label or url.rsplit("/", 1)[-1], "url": url})
    for image in soup.select("img[src]"):
        url = _safe_url(image.get("src", ""), post_url)
        if url:
            found.setdefault(url, {"titulo": image.get("alt", "") or url.rsplit("/", 1)[-1], "url": url})
    return list(found.values())


def parse_board_page(page_html: str, board_url: str = WEB_BOARD_URL) -> list[dict[str, Any]]:
    """Parse all notices displayed on the municipal board's public listing page."""
    soup = BeautifulSoup(page_html, "html.parser")
    posts = soup.select(".post.category-tablon-de-anuncios")
    if not posts:
        raise ValueError("La página municipal no contiene entradas del Tablón de anuncios")
    results: list[dict[str, Any]] = []
    for post in posts:
        heading = post.select_one("h1 a[href], h2 a[href], h3 a[href], .entry-title a[href]")
        if not heading:
            continue
        post_url = _safe_url(heading.get("href", ""), board_url)
        if not post_url or urlparse(post_url).hostname != HOST:
            continue
        match = re.search(r"\bpost-(\d+)\b", " ".join(post.get("class", [])))
        if not match:
            continue
        date_el = post.select_one(".post-date, time[datetime]")
        date = _iso_date(date_el.get("datetime")) if date_el and date_el.get("datetime") else None
        if not date and date_el:
            raw_date = date_el.get_text(" ", strip=True).split("|")[0].strip()
            months = {
                "enero": "01", "febrero": "02", "marzo": "03", "abril": "04",
                "mayo": "05", "junio": "06", "julio": "07", "agosto": "08",
                "septiembre": "09", "octubre": "10", "noviembre": "11", "diciembre": "12",
            }
            spanish = re.search(r"(\d{1,2}) de ([a-záéíóú]+) de (\d{4})", raw_date, re.I)
            if spanish and spanish.group(2).lower() in months:
                date = f"{int(spanish.group(3)):04d}-{months[spanish.group(2).lower()]}-{int(spanish.group(1)):02d}"
            for fmt in ("%d/%m/%Y",):
                try:
                    date = datetime.strptime(raw_date, fmt).date().isoformat()
                    break
                except ValueError:
                    pass
        teaser = post.select_one(".teaser, .entry-summary")
        results.append({
            "id": f"torrenueva-costa-wp-{match.group(1)}",
            "fuente": "wordpress-tablon-municipal",
            "documento_id": match.group(1),
            "url": post_url,
            "titulo": _visible_text(heading.decode_contents()),
            "fecha_publicacion": date,
            "categoria": "Tablón de anuncios",
            "descripcion": _visible_text(teaser.decode_contents()) if teaser else None,
            "adjuntos": [],
        })
    return results


def parse_archive_post(post: dict[str, Any]) -> dict[str, Any]:
    post_id = str(post.get("id") or "").strip()
    url = _safe_url(str(post.get("link") or ""), ARCHIVE_URL)
    if not post_id.isdigit() or not url or urlparse(url).hostname != HOST:
        raise ValueError("Entrada de archivo sin ID o URL municipal verificable")
    title = _visible_text((post.get("title") or {}).get("rendered", ""))
    content_html = (post.get("content") or {}).get("rendered", "")
    excerpt_html = (post.get("excerpt") or {}).get("rendered", "")
    description = _visible_text(content_html) or _visible_text(excerpt_html)
    category_ids = post.get("categories") or []
    return {
        "id": f"torrenueva-costa-wp-{post_id}",
        "fuente": "wordpress-archivo-tablon-municipal",
        "documento_id": post_id,
        "url": url,
        "titulo": title,
        "fecha_publicacion": _iso_date(post.get("date")),
        "categoria": "Tablón de anuncios" if category_ids else None,
        "descripcion": description or None,
        "procedimiento": None,
        "adjuntos": _attachments(content_html, url),
    }


class TorrenuevaCostaAyuntamientoAdapter(AyuntamientoAdapter):
    """Reader for the municipal notice listing and its complete public archive."""

    @staticmethod
    def _no_rows(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._no_rows(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._no_rows(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[str], requests.Response] | None = None,
        delay_s: float = 0.0,
    ) -> BoardResult:
        """Return the municipal listing and archive while MOAD coverage is pending."""
        parsed = urlparse(board_url)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != HOST:
            raise ValueError("El tablón debe pertenecer al Ayuntamiento de Torrenueva Costa")
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT, "Accept": "text/html,application/json"})

        def get(url: str) -> requests.Response:
            if fetch is not None:
                response = fetch(url)
            else:
                response = session.get(url, timeout=45)
            response.raise_for_status()
            return response

        by_id: dict[str, dict[str, Any]] = {}
        clicks = 0
        try:
            page = get(board_url)
            clicks += 1
            for row in parse_board_page(page.text, board_url):
                by_id.setdefault(row["id"], row)
        except Exception:
            # The archive may still return useful records.
            pass

        try:
            cat_response = get(f"{API_ROOT}/categories?slug=tablon-de-anuncios")
            clicks += 1
            categories = cat_response.json()
            category = next((c for c in categories if c.get("slug") == "tablon-de-anuncios"), None)
            if not category or not str(category.get("id", "")).isdigit():
                raise ValueError("No se encontró la categoría pública del tablón municipal")
            pages = min((int(category.get("count") or 0) + 99) // 100, MAX_ARCHIVE_PAGES)
            page_no = 1
            while page_no <= pages:
                if page_no > 1 and delay_s:
                    time.sleep(delay_s)
                url = (f"{API_ROOT}/posts?categories={category['id']}&per_page=100&page={page_no}"
                       "&_fields=id,date,link,title,excerpt,content,categories")
                response = get(url)
                clicks += 1
                posts = response.json()
                if not isinstance(posts, list):
                    raise ValueError(f"Respuesta de archivo inválida en página {page_no}")
                for post in posts:
                    row = parse_archive_post(post)
                    # Preserve richer archive body/attachments when the same post
                    # also appears in the compact listing page.
                    by_id[row["id"]] = row
                total_pages = response.headers.get("X-WP-TotalPages")
                if total_pages:
                    pages = min(int(total_pages), MAX_ARCHIVE_PAGES)
                page_no += 1
        except Exception:
            # Preserve the municipal notices gathered before an archive failure.
            pass
        # The dedicated provincial MOAD board exposes an empty JSF shell and
        # its results and historical index are not covered by this reader.
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=True)
