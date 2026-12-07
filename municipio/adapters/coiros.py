"""Reader for the complete public notice board of Concello de Coirós."""
from __future__ import annotations

import hashlib
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.coiros.es/sxc/es/informacion/tablon/index.html"
OFFICIAL_HOST = "sede.coiros.es"
MAX_PAGES = 100
USER_AGENT = "homes-municipio-coiros/1.0"


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def _clean(value: str) -> str:
    return " ".join(value.split())


def _source_url(url: str, base: str) -> str | None:
    absolute = urljoin(base, url.strip())
    parsed = urlparse(absolute)
    if parsed.scheme not in {"http", "https"} or parsed.hostname != OFFICIAL_HOST:
        return None
    return absolute


def _page_number(url: str, listing_url: str) -> int | None:
    parsed, base = urlparse(url), urlparse(listing_url)
    if parsed.hostname != OFFICIAL_HOST or parsed.path != base.path:
        return None
    values = parse_qs(parsed.query).get("page", [])
    if len(values) != 1 or not values[0].isdigit():
        return None
    return int(values[0])


def _listing_page(html: str, listing_url: str) -> tuple[list[dict[str, Any]], list[str], bool]:
    soup = BeautifulSoup(html, "html.parser")
    containers = soup.select(".noticia")
    notices: list[dict[str, Any]] = []
    for container in containers:
        link = container.select_one("h3 a[href]") or container.select_one("a[href]")
        if not link:
            continue
        detail_url = _source_url(link.get("href", ""), listing_url)
        if not detail_url:
            continue
        heading = container.select_one("h3")
        date_el = container.select_one(".fecha")
        paragraphs = container.find_all("p", recursive=False)
        title_el = next((p for p in paragraphs if "fecha" not in p.get("class", [])), None)
        title = _clean(title_el.get_text(" ", strip=True)) if title_el else ""
        category = _clean(heading.get_text(" ", strip=True)) if heading else ""
        if not title:
            continue
        notices.append({
            "id": "coiros-tablon-" + hashlib.sha256(detail_url.encode("utf-8")).hexdigest()[:24],
            "url": detail_url,
            "titulo": title,
            "categoria": category or None,
            "fecha_publicacion": _iso_date(date_el.get_text(" ", strip=True) if date_el else None),
        })

    pages = []
    for link in soup.select("a[href]"):
        absolute = _source_url(link.get("href", ""), listing_url)
        number = _page_number(absolute, listing_url) if absolute else None
        if number == 1:
            absolute = urlunparse(urlparse(listing_url)._replace(query="", fragment=""))
        if absolute and number is not None:
            pages.append(absolute)
    # Treat a zero-row response as complete only when the source explicitly
    # says it found no results; an empty/changed template is a coverage gap.
    page_text = _clean(soup.get_text(" ", strip=True)).casefold()
    confirmed_empty = not notices and any(message in page_text for message in (
        "no hay anuncios", "no existen anuncios", "no hay resultados",
        "non hai anuncios", "non existen anuncios", "non hai resultados",
    ))
    return notices, pages, confirmed_empty


def _detail_fields(html: str, detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".col-md-9.fondoContendor")
    if content is None:
        raise ValueError(f"detail page is not a public notice: {detail_url}")
    category_el = content.select_one("h2")
    title_el = content.select_one("p.top40")
    date_el = content.select_one(".row div:not([class])")
    # In the official template, EXP and procedure/description text are direct
    # paragraphs of .article. Preserve all explicit values, without inference.
    article = content.select_one(".article")
    # The portal wraps source prose in a nonstandard <contenido> element.
    paragraphs = article.find_all("p") if article else []
    expediente = None
    procedure = None
    descriptions: list[str] = []
    for paragraph in paragraphs:
        text = _clean(paragraph.get_text(" ", strip=True))
        match = re.match(r"EXP\s*:\s*(.+)", text, re.I)
        if match:
            expediente = match.group(1).strip()
        elif text and procedure is None:
            procedure = text
        elif text:
            descriptions.append(text)
    attachments = []
    for link in content.select(".listado-pag a[href]"):
        target = _source_url(link.get("href", ""), detail_url)
        if target:
            attachments.append({"titulo": _clean(link.get_text(" ", strip=True)), "url": target})
    # Capture the official "justificante" too; it documents publication and
    # is source evidence, even though its heading is not part of .listado-pag.
    for block in content.select(".listado-pag"):
        link = block.select_one("a[href]")
        if link and "pdf" in (" ".join(link.get("class", []))).lower():
            target = _source_url(link.get("href", ""), detail_url)
            if target:
                attachments.append({"titulo": _clean(link.get_text(" ", strip=True)), "url": target})
    unique = {item["url"]: item for item in attachments}
    return {
        "titulo": _clean(title_el.get_text(" ", strip=True)) if title_el else None,
        "categoria": _clean(category_el.get_text(" ", strip=True)) if category_el else None,
        "fecha_publicacion": _iso_date(date_el.get_text(" ", strip=True) if date_el else None),
        "expediente": expediente,
        "procedimiento": procedure,
        "descripcion": "\n".join(descriptions) or None,
        "adjuntos": list(unique.values()),
    }


class CoirosAyuntamientoAdapter(AyuntamientoAdapter):
    """Fetch every page and every public detail page in the official board."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sede.coiros.es")

    @staticmethod
    def _fetch(url: str) -> str:
        response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != OFFICIAL_HOST:
            raise ValueError("unexpected redirect away from the official Coirós sede")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != OFFICIAL_HOST:
            raise ValueError("board_url must use the official sede.coiros.es host")
        queue = [board_url]
        visited: set[str] = set()
        rows: dict[str, dict[str, Any]] = {}
        truncated = False
        pages_count = 0
        while queue:
            page_url = queue.pop(0)
            if page_url in visited:
                continue
            if pages_count >= MAX_PAGES:
                truncated = True
                break
            visited.add(page_url)
            pages_count += 1
            try:
                page_html = self._fetch(page_url)
            except Exception:
                truncated = True
                break
            listed, page_links, confirmed_empty = _listing_page(page_html, board_url)
            if not listed and not confirmed_empty:
                truncated = True
                break
            for next_url in page_links:
                if next_url not in visited and next_url not in queue:
                    queue.append(next_url)
            for item in listed:
                record = dict(item)
                try:
                    time.sleep(float(self.config.get("request_delay_s", 0.1)))
                    fields = _detail_fields(self._fetch(item["url"]), item["url"])
                    record.update({key: value for key, value in fields.items() if value is not None})
                except Exception:
                    # Preserve listing evidence and mark the union incomplete.
                    truncated = True
                rows.setdefault(record["id"], record)
        return BoardResult(
            board_url=board_url,
            anuncios=list(rows.values()),
            clicks=max(pages_count - 1, 0),
            truncated=truncated or bool(queue),
        )

    # This municipality has no verified public licence/project inventory.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
