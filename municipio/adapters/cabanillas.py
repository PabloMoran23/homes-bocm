"""Capture of Cabanillas' municipal notice lists and planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

INE = "31062"
NAME = "Cabanillas"
NOTICE_ARCHIVE = "https://www.cabanillas.es/tablon-de-anuncios/"
PLANNING_PAGE = "https://www.cabanillas.es/urbanismo-municipal/"
SITE_HOST = "www.cabanillas.es"
USER_AGENT = "homes-municipio-cabanillas/1.0"
MAX_ARCHIVE_PAGES = 100


def _iso_date(raw: str) -> str | None:
    raw = " ".join(raw.split()).strip()
    for pattern in ("%d %b %Y", "%d %B %Y", "%d %B, %Y"):
        try:
            return datetime.strptime(raw, pattern).date().isoformat()
        except ValueError:
            continue
    # Spanish abbreviated month names are not consistently available in all locales.
    match = re.fullmatch(r"(\d{1,2})\s+([A-Za-zÁÉÍÓÚáéíóú.]+)\s+(\d{4})", raw)
    if not match:
        return None
    months = {"ene": 1, "enero": 1, "feb": 2, "febrero": 2, "mar": 3, "marzo": 3,
              "abr": 4, "abril": 4, "may": 5, "mayo": 5, "jun": 6, "junio": 6,
              "jul": 7, "julio": 7, "ago": 8, "agosto": 8, "sep": 9,
              "septiembre": 9, "oct": 10, "octubre": 10, "nov": 11,
              "noviembre": 11, "dic": 12, "diciembre": 12}
    month = months.get(match.group(2).lower().rstrip("."))
    if not month:
        return None
    try:
        return datetime(int(match.group(3)), month, int(match.group(1))).date().isoformat()
    except ValueError:
        return None


def parse_notice_page(page_html: str, page_url: str) -> list[dict[str, Any]]:
    """Parse all notice posts on one official WordPress archive page."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows = []
    for article in soup.select("article.post"):
        title_el = article.select_one(".entry-title, h1, h2, h3")
        if not title_el:
            continue
        title = title_el.get_text(" ", strip=True)
        link_el = title_el.select_one("a[href]") or article.select_one("a[href]")
        source_url = urljoin(page_url, link_el.get("href", "")) if link_el else page_url
        post_match = re.search(r"\bpost-(\d+)\b", " ".join(article.get("class", [])) + " " + str(article.get("id", "")))
        if urlparse(source_url).hostname != SITE_HOST:
            continue
        post_id = post_match.group(1) if post_match else hashlib.sha256(source_url.encode()).hexdigest()[:20]
        date_el = article.select_one("time[datetime], .post-date")
        date_raw = date_el.get("datetime", "") if date_el and date_el.name == "time" else (date_el.get_text(" ", strip=True) if date_el else "")
        cats = []
        for cls in article.get("class", []):
            if cls.startswith("category-"):
                cats.append(cls.removeprefix("category-").replace("-", " "))
        excerpt = article.select_one(".entry-content, .post-content, .entry-summary")
        description = excerpt.get_text(" ", strip=True) if excerpt else ""
        rows.append({
            "id": f"cabanillas-web-{post_id}", "fuente": "web_municipal",
            "sede": SITE_HOST, "documento_id": post_id,
            "url": source_url, "url_listado": page_url, "titulo": title,
            "fecha_publicacion": _iso_date(date_raw),
            "categoria": ", ".join(cats) if cats else None,
            "descripcion": description or None, "adjuntos": [],
        })
    return rows


def _detail_metadata(detail_html: str, detail_url: str) -> tuple[str | None, list[dict[str, str]]]:
    soup = BeautifulSoup(detail_html, "html.parser")
    cats = [a.get_text(" ", strip=True) for a in soup.select(".entry-categories a, .post-categories a") if a.get_text(strip=True)]
    content = soup.select_one(".entry-content, .post-content")
    attachments: dict[str, dict[str, str]] = {}
    if content:
        for a in content.select("a[href]"):
            href = urljoin(detail_url, a["href"])
            parsed = urlparse(href)
            if parsed.scheme not in {"http", "https"}:
                continue
            if parsed.hostname == SITE_HOST and parsed.path.rstrip("/") in {"", urlparse(detail_url).path.rstrip("/")}:
                continue
            label = a.get_text(" ", strip=True) or Path(parsed.path).name or href
            attachments.setdefault(href, {"titulo": label, "url": href})
    return (", ".join(cats) if cats else None, list(attachments.values()))


def collect_municipal_archive(
    start_url: str = NOTICE_ARCHIVE,
    *, fetch: Callable[[str], str] | None = None,
    delay_s: float = 0.1,
    sleep: Callable[[float], None] = time.sleep,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Read every discoverable archive page and detail page, preserving failures."""
    if fetch is None:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})

        def fetch(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != SITE_HOST:
                raise ValueError(f"unexpected redirect from official archive: {response.url}")
            return response.text

    pending = [start_url]
    visited: set[str] = set()
    entries: dict[str, dict[str, Any]] = {}
    truncated = False
    while pending and len(visited) < max_pages:
        page_url = pending.pop(0)
        if page_url in visited:
            continue
        visited.add(page_url)
        try:
            html = fetch(page_url)
        except Exception:
            truncated = True
            continue
        soup = BeautifulSoup(html, "html.parser")
        found = parse_notice_page(html, page_url)
        for rec in found:
            entries.setdefault(rec["id"], rec)
        # Follow every pagination link in the archive, including page numbers
        # skipped by WordPress' compact “…” navigation.
        for a in soup.select(".pagination a[href], .nav-links a[href], a.next[href], a[rel~=next]"):
            target = urljoin(page_url, a["href"])
            if urlparse(target).hostname == SITE_HOST and "/tablon-de-anuncios/" in urlparse(target).path and target not in visited and target not in pending:
                pending.append(target)
        # The theme only displays a subset of page numbers with an ellipsis;
        # fill intermediate canonical WordPress page URLs up to the largest one.
        page_nums = []
        for a in soup.select(".pagination a[href], .pagination span"):
            m = re.search(r"/page/(\d+)/?", a.get("href", ""))
            if m:
                page_nums.append(int(m.group(1)))
            elif a.get_text(strip=True).isdigit():
                page_nums.append(int(a.get_text(strip=True)))
        if page_nums:
            maximum = max(page_nums)
            root = start_url.rstrip("/") + "/"
            for number in range(2, maximum + 1):
                target = urljoin(root, f"page/{number}/")
                if target not in visited and target not in pending:
                    pending.append(target)
        if pending:
            sleep(delay_s)
    if pending:
        truncated = True

    for rec in list(entries.values()):
        if not rec.get("url") or rec["url"] == rec.get("url_listado"):
            continue
        try:
            detail_html = fetch(rec["url"])
            category, attachments = _detail_metadata(detail_html, rec["url"])
            if category:
                rec["categoria"] = category
            rec["adjuntos"] = attachments
            detail = BeautifulSoup(detail_html, "html.parser").select_one(".entry-content, .post-content")
            if detail:
                rec["descripcion"] = detail.get_text(" ", strip=True) or rec.get("descripcion")
        except Exception:
            truncated = True
        if delay_s:
            sleep(delay_s)
    return BoardResult(start_url, list(entries.values()), max(0, len(visited) - 1), truncated)


def parse_planning_inventory(page_html: str, page_url: str = PLANNING_PAGE) -> list[dict[str, Any]]:
    """Extract named instruments/projects from the municipality's urbanism page."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows = {}
    for a in soup.select("a[href]"):
        title = a.get_text(" ", strip=True)
        url = urljoin(page_url, a["href"])
        if urlparse(url).scheme not in {"http", "https"} or urlparse(url).hostname not in {SITE_HOST, "cabanillas.es"}:
            continue
        path = urlparse(url).path.lower()
        if "/wp-content/uploads/" not in path and path != "/modificacion-de-la-normativa-urbanistica/":
            continue
        if not re.search(r"plan|urbaniz|reparcel|normas subsidiarias|peau|unidad de ejecuci[oó]n", title, re.I):
            continue
        key = "cabanillas-proyecto-" + hashlib.sha256(url.encode()).hexdigest()[:16]
        rows.setdefault(key, {
            "id": key, "municipio": NAME, "codigo_ine": INE, "titulo": title,
            "tipo": "documento urbanístico publicado", "fecha": None,
            "fecha_publicacion": None, "url": url, "inventory_url": page_url,
            "source": "ayuntamiento", "origen": "inventario_urbanismo_municipal",
            "publication_ready": False, "geometry_status": "unavailable",
        })
    if not rows:
        raise ValueError("No named planning/project documents found in the municipal inventory")
    return list(rows.values())


class CabanillasAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the full Gestiona board and all pages of the official web archive."""
        config = self.config
        municipal_url = config.get("municipal_board_url", NOTICE_ARCHIVE)
        delay = float(config.get("request_delay_s", 0.1))
        gestiona = read_board(board_url, delay_s=delay)
        archive = collect_municipal_archive(municipal_url, delay_s=delay)
        combined: dict[str, dict[str, Any]] = {}
        by_source_document: dict[tuple[str, str], str] = {}
        by_title_date: dict[tuple[str, str, str], str] = {}
        for rec in [*gestiona.anuncios, *archive.anuncios]:
            source_key = (str(rec.get("sede") or ""), str(rec.get("documento_id") or ""))
            if source_key[1] and source_key in by_source_document:
                continue
            title = unicodedata.normalize("NFKD", str(rec.get("titulo") or "").casefold())
            title = "".join(char for char in title if not unicodedata.combining(char))
            title = re.sub(r"\s+", " ", title).strip()
            semantic_key = (title, str(rec.get("fecha_publicacion") or ""), str(rec.get("expediente") or ""))
            if semantic_key[0] and semantic_key in by_title_date:
                continue
            combined.setdefault(rec["id"], rec)
            if source_key[1]:
                by_source_document[source_key] = rec["id"]
            if semantic_key[0]:
                by_title_date[semantic_key] = rec["id"]
        return BoardResult(
            board_url=board_url, anuncios=list(combined.values()),
            clicks=gestiona.clicks + archive.clicks,
            truncated=gestiona.truncated or archive.truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        url = self.config.get("planning_url", PLANNING_PAGE)
        response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != SITE_HOST:
            raise ValueError("Unexpected redirect from municipal planning inventory")
        rows = parse_planning_inventory(response.text, response.url)
        return {**self._write(out_jsonl, rows), "source": response.url, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
