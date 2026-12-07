"""Capture the official municipal notice archive and Gestiona notice board."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_LIST_URL = "https://www.villafrancadeloscaballeros.es/ayuntamiento/tabl%C3%B3n-de-anuncios"
GESTIONA_BOARD_URL = "https://villafrancadeloscaballeros.sedelectronica.es/board/"
USER_AGENT = "homes-municipio-villafranca/1.0"
MAX_LIST_PAGES = 30
MAX_ARTICLES = 500
DATE_RE = re.compile(r"\b(\d{1,2})\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)\s+(\d{4})\b")
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _stable_id(source: str, document: str) -> str:
    digest = hashlib.sha256(f"{source}|{document}".encode("utf-8")).hexdigest()[:24]
    return f"villafranca-45187-{digest}"


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    match = DATE_RE.search(value)
    if not match:
        return None
    day, month, year = match.groups()
    month_num = MONTHS.get(month.casefold())
    if not month_num:
        return None
    try:
        from datetime import date
        return date(int(year), month_num, int(day)).isoformat()
    except ValueError:
        return None


def parse_municipal_listing(page_html: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Return every notice link in one official archive page and its page links."""
    soup = BeautifulSoup(page_html, "html.parser")
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in soup.select("table tr"):
        link = row.select_one("a[href]")
        if not link:
            continue
        target = urljoin(page_url, link.get("href", ""))
        path = urlparse(target).path
        if not path.startswith("/ayuntamiento/tablón-de-anuncios/"):
            continue
        title = link.get_text(" ", strip=True)
        if not title or target in seen:
            continue
        seen.add(target)
        row_text = row.get_text(" ", strip=True)
        items.append({
            "titulo": title,
            "url": target,
            "fuente_url": page_url,
            "categoria": "Tablón de anuncios",
            "fecha_publicacion": _iso_date(row_text),
        })

    pages: list[str] = []
    for link in soup.select("nav.pagination__wrapper a[href], nav.pagination-wrapper a[href]"):
        target = urljoin(page_url, link.get("href", ""))
        if urlparse(target).hostname == urlparse(MUNICIPAL_LIST_URL).hostname and "start=" in target:
            if target not in pages:
                pages.append(target)
    return items, pages


def parse_municipal_article(page_html: str, article_url: str, listing: dict[str, Any]) -> dict[str, Any]:
    """Add explicit article metadata, body text and attachment links."""
    soup = BeautifulSoup(page_html, "html.parser")
    article = soup.select_one("main .com-content-article, main article, [itemprop='articleBody']") or soup
    h1 = article.select_one("h1")
    title = h1.get_text(" ", strip=True) if h1 else listing["titulo"]
    dates: list[str] = []
    # Joomla places publication metadata beside (rather than inside) its body on
    # this template. The first two times in the main document are publication
    # and last update; take them from the page, while avoiding unrelated modules.
    for time_el in soup.select("main time[datetime]"):
        iso = time_el.get("datetime", "")[:10]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", iso):
            dates.append(iso)
    if not dates:
        for date_el in article.select(".published, .article-info"):
            iso = _iso_date(date_el.get_text(" ", strip=True))
            if iso:
                dates.append(iso)
    body = article.select_one("[itemprop='articleBody'], .com-content-article__body, .article-body")
    if body is None:
        body = article
    description = body.get_text(" ", strip=True)
    attachment_links: list[dict[str, str]] = []
    for link in body.select("a[href]"):
        target = urljoin(article_url, link.get("href", ""))
        if urlparse(target).scheme not in {"http", "https"}:
            continue
        if target == article_url or urlparse(target).hostname != urlparse(article_url).hostname:
            continue
        label = link.get_text(" ", strip=True) or target.rsplit("/", 1)[-1]
        if target not in {item["url"] for item in attachment_links}:
            attachment_links.append({"titulo": label, "url": target})
    result = dict(listing)
    result.update({
        "titulo": title,
        "url": article_url,
        "descripcion": description or None,
        "adjuntos": attachment_links,
    })
    if dates:
        result["fecha_publicacion"] = dates[0]
        if len(dates) > 1:
            result["fecha_actualizacion"] = dates[1]
    return result


def _norm_key(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value.casefold())
    return " ".join("".join(c for c in normalized if not unicodedata.combining(c)).split())


def _merge_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    for record in records:
        title = str(record.get("titulo") or "")
        date = str(record.get("fecha_publicacion") or "")
        normalized_title = _norm_key(title)
        if not normalized_title:
            continue
        candidate = next((item for item in merged
                          if _norm_key(str(item.get("titulo") or "")) == normalized_title
                          and str(item.get("fecha_publicacion") or "") == date
                          and (item.get("url") == record.get("url")
                               or bool(item.get("sede")) != bool(record.get("sede")))), None)
        if candidate is None:
            candidate = dict(record)
            stable_document = record.get("documento_id") or record.get("url") or (title + "|" + date)
            candidate["id"] = _stable_id("villafranca-45187", str(stable_document))
            merged.append(candidate)
            continue
        current = candidate
        for name, value in record.items():
            if value and not current.get(name):
                current[name] = value
        sources = list(current.get("fuentes") or [current.get("url")])
        for source in (record.get("url"), record.get("fuente_url")):
            if source and source not in sources:
                sources.append(source)
        current["fuentes"] = sources
    return merged


class VillafrancaDeLosCaballerosAdapter(AyuntamientoAdapter):
    slug = "villafranca-de-los-caballeros"

    def _save_evidence(self, name: str, content: str) -> None:
        root = self.config.get("source_evidence_dir")
        if not root:
            return
        path = Path(str(root))
        path.mkdir(parents=True, exist_ok=True)
        (path / name).write_text(content, encoding="utf-8")

    def read_anuncios(self, board_url: str) -> BoardResult:
        board_url = board_url or GESTIONA_BOARD_URL
        notices: list[dict[str, Any]] = []
        errors: list[str] = []
        truncated = False
        clicks = 0

        try:
            # Keep Gestiona's Wicket session and pagination handling in the shared reader.
            evidence_session = requests.Session()
            evidence_session.headers.update({"User-Agent": USER_AGENT})
            board_response = evidence_session.get(board_url, timeout=30)
            board_response.raise_for_status()
            self._save_evidence("gestiona-board.html", board_response.text)
            board = read_board(board_url, delay_s=0)
            notices.extend(board.anuncios)
            clicks += board.clicks
            truncated = truncated or board.truncated
        except Exception as exc:  # noqa: BLE001 - retain usable official sources
            errors.append(f"Gestiona {board_url}: {type(exc).__name__}: {exc}")
            truncated = True

        session = requests.Session()
        session.headers.update({"User-Agent": str(self.config.get("user_agent") or USER_AGENT)})
        list_url = str(self.config.get("municipal_board_url") or MUNICIPAL_LIST_URL)
        queue = [list_url]
        visited: set[str] = set()
        article_map: dict[str, dict[str, Any]] = {}
        detail_successes = 0
        while queue and len(visited) < MAX_LIST_PAGES:
            current_url = queue.pop(0)
            if current_url in visited:
                # Page-number links naturally point back to already visited pages.
                continue
            visited.add(current_url)
            try:
                response = session.get(current_url, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != urlparse(list_url).hostname:
                    raise ValueError(f"redirected outside official municipal site: {response.url}")
                listing_html = response.text
                self._save_evidence(f"municipal-list-{len(visited):02d}.html", listing_html)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Listado {current_url}: {type(exc).__name__}: {exc}")
                truncated = True
                continue
            items, pages = parse_municipal_listing(listing_html, response.url)
            for page in pages:
                if page not in visited and page not in queue:
                    queue.append(page)
            if len(visited) == 1:
                # The first response exposes the complete archive page count through
                # its own paginator, including intermediate and final page links.
                pass
            for item in items:
                article_map.setdefault(item["url"], item)
            clicks += 1
        if queue:
            truncated = True
            errors.append(f"Archivo municipal excede el límite de {MAX_LIST_PAGES} páginas")
        if len(article_map) > MAX_ARTICLES:
            article_map = dict(list(article_map.items())[:MAX_ARTICLES])
            truncated = True
            errors.append(f"Archivo municipal excede el límite de {MAX_ARTICLES} anuncios")

        for index, (article_url, listing) in enumerate(article_map.items(), start=1):
            try:
                response = session.get(article_url, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != urlparse(list_url).hostname:
                    raise ValueError(f"redirected outside official municipal site: {response.url}")
                self._save_evidence(f"municipal-article-{index:03d}.html", response.text)
                notices.append(parse_municipal_article(response.text, response.url, listing))
                detail_successes += 1
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Anuncio {article_url}: {type(exc).__name__}: {exc}")
                truncated = True
                notices.append(listing)

        deduplicated = _merge_records(notices)
        if errors:
            self._save_evidence("capture-errors.json", json.dumps(errors, ensure_ascii=False, indent=2))
        self._save_evidence("capture-summary.json", json.dumps({
            "official_sources": [board_url, list_url],
            "gestiona_notice_count": len(board.anuncios) if "board" in locals() else 0,
            "municipal_listing_pages_visited": len(visited),
            "municipal_listing_page_urls": sorted(visited),
            "municipal_listing_notice_links": len(article_map),
            "municipal_article_pages_fetched": detail_successes,
            "municipal_article_pages_failed": len(article_map) - detail_successes,
            "deduplicated_union_count": len(deduplicated),
            "records_with_publication_date": sum(bool(item.get("fecha_publicacion")) for item in deduplicated),
            "records_with_description": sum(bool(item.get("descripcion")) for item in deduplicated),
            "records_with_attachments": sum(bool(item.get("adjuntos")) for item in deduplicated),
            "truncated": truncated,
            "errors": errors,
        }, ensure_ascii=False, indent=2))
        # Extra diagnostic attributes are intentionally harmless to the shared contract.
        result = BoardResult(board_url=board_url, anuncios=deduplicated, clicks=clicks, truncated=truncated)
        result.pages_visited = len(visited)  # type: ignore[attr-defined]
        result.source_errors = errors  # type: ignore[attr-defined]
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified current project register"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
