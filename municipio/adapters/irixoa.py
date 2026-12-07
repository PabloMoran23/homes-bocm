"""Public Irixoa notice board hosted by Deputación da Coruña (SXC)."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.irixoa.es/sxc/es/informacion/tablon/"
HOST = "sede.irixoa.es"
USER_AGENT = "homes-municipio-irixoa/1.0 (public read-only notice capture)"
ARCHIVE_START = "01/01/1900"
ARCHIVE_END = "31/12/2099"
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_EXPEDIENTE = re.compile(r"^\s*(?:EXP(?:EDIENTE)?\s*[:.]?\s*)\s*(.+?)\s*$", re.I)
_RESULT_COUNT = re.compile(r"\b(\d+)\s+resultados?\b", re.I)


def iso_date(value: str | None) -> str | None:
    match = _DATE.match(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_listing(html: str, page_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse all notice cards without filtering category, subject, or date."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for card in soup.select("div.noticia"):
        anchor = card.select_one("h3 a[href]")
        if not anchor:
            continue
        title_node = next(
            (p for p in card.find_all("p") if "fecha" not in p.get("class", [])),
            None,
        )
        title = title_node.get_text(" ", strip=True) if title_node else ""
        category = anchor.get_text(" ", strip=True)
        if not title or not category:
            continue
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != HOST or not parsed.path.startswith("/sxc/"):
            continue
        canonical = url.split("#", 1)[0]
        # SXC embeds a stable document key in each official page URL.
        document_key = parsed.path.rsplit("/", 1)[-1]
        identity = hashlib.sha256(f"{HOST}|{document_key}".encode()).hexdigest()[:24]
        date_node = card.select_one("p.fecha")
        date_text = date_node.get_text(" ", strip=True) if date_node else ""
        rows.append({
            "id": f"sxc-irixoa-{identity}",
            "fuente": "sxc_irixoa",
            "sede": HOST,
            "documento_id": document_key.removesuffix(".html"),
            "url": canonical,
            "categoria": category,
            "titulo": title,
            "fecha_publicacion": iso_date(date_text),
        })
    return rows


def pagination_urls(html: str, page_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    found = []
    for anchor in soup.select('a[href*="page="]'):
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.scheme == "https" and parsed.hostname == HOST and parsed.path.endswith("/tablon/index.html") and target not in found:
            found.append(target)
    return found


def collect_listings(
    html: str,
    page_url: str,
    fetch_page: Callable[[str], str],
    *,
    max_pages: int = 500,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Collect every linked public result page, preserving rows on partial failures."""
    rows: dict[str, dict[str, Any]] = {}
    visited: set[str] = set()
    queue = [page_url]
    first_html = html
    truncated = False
    while queue:
        url = queue.pop(0)
        if url in visited:
            continue
        if len(visited) >= max_pages:
            truncated = True
            break
        visited.add(url)
        try:
            body = first_html if url == page_url else fetch_page(url)
        except Exception:
            truncated = True
            continue
        page_rows = parse_listing(body, url)
        for row in page_rows:
            rows.setdefault(row["id"], row)
        next_urls = pagination_urls(body, url)
        # A page URL that loops to itself or an already visited page is a gap,
        # unless it is just the current-page marker among normal page links.
        for next_url in next_urls:
            if next_url in visited or next_url in queue:
                continue
            queue.append(next_url)
    return list(rows.values()), max(0, len(visited) - 1), truncated


def dedupe_listings(*sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Union localized copies by the SXC document key, preferring Spanish text."""
    unique: dict[str, dict[str, Any]] = {}
    for source_rows in sources:
        for row in source_rows:
            unique.setdefault(row["id"], row)
    return list(unique.values())


def parse_detail(html: str, row: dict[str, Any], detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    article = soup.select_one(".fondoContendor .article")
    content = article.select_one("contenido") if article else None
    paragraphs = [p.get_text(" ", strip=True) for p in content.select("p") if p.get_text(" ", strip=True)] if content else []
    expediente = None
    description_parts = []
    for text in paragraphs:
        match = _EXPEDIENTE.match(text)
        if match:
            expediente = match.group(1).strip()
        elif text != row.get("titulo"):
            description_parts.append(text)
    attachments = []
    if article:
        for anchor in article.select('a[href]'):
            target = urljoin(detail_url, anchor["href"])
            parsed = urlparse(target)
            if parsed.scheme == "https" and parsed.hostname == HOST and "/recursos/downloads/Tablon/" in parsed.path:
                attachments.append({
                    "titulo": anchor.get("title") or anchor.get_text(" ", strip=True),
                    "url": target,
                })
    return {
        **row,
        "expediente": expediente,
        "descripcion": "\n".join(dict.fromkeys(description_parts)) or None,
        # The source exposes no procedure field; its original category is retained.
        "procedimiento": None,
        "adjuntos": attachments,
    }


class IrixoaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sede.irixoa.es")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    @staticmethod
    def _check_response(response: requests.Response) -> str:
        response.raise_for_status()
        if urlparse(response.url).scheme != "https" or urlparse(response.url).hostname != HOST:
            raise ValueError(f"Unexpected redirect outside official Irixoa board: {response.url}")
        return response.text

    def _get(self, url: str) -> str:
        return self._check_response(self.session.get(url, timeout=40))

    def read_anuncios(self, board_url: str) -> BoardResult:
        parsed = urlparse(board_url)
        if parsed.scheme != "https" or parsed.hostname != HOST or "/informacion/tablon" not in parsed.path:
            raise ValueError(f"Unexpected Irixoa notice board URL: {board_url}")

        # Both language views are official copies of the same board. The blank
        # subject plus broad bounds opens each complete public archive; union by
        # document key because a notice can be absent from one translation.
        es_url = board_url.replace("/gl/", "/es/")
        gl_url = board_url.replace("/es/", "/gl/")
        archive_rows = []
        page_clicks = 0
        truncated = False
        for archive_url in dict.fromkeys((es_url, gl_url)):
            response = self.session.post(
                archive_url,
                data={"query": "", "search": "search", "startDate": ARCHIVE_START, "endDate": ARCHIVE_END},
                timeout=40,
            )
            archive_html = self._check_response(response)
            count_match = _RESULT_COUNT.search(BeautifulSoup(archive_html, "html.parser").get_text(" ", strip=True))
            expected_count = int(count_match.group(1)) if count_match else None
            language_rows, clicks, source_truncated = collect_listings(archive_html, response.url, self._get)
            archive_rows.append(language_rows)
            page_clicks += clicks
            truncated = truncated or source_truncated or expected_count is None or expected_count != len(language_rows)
        listing = dedupe_listings(*archive_rows)

        complete_rows = []
        for row in listing:
            try:
                complete_rows.append(parse_detail(self._get(row["url"]), row, row["url"]))
            except Exception:
                truncated = True
                complete_rows.append({**row, "expediente": None, "descripcion": None, "procedimiento": None, "adjuntos": []})
        return BoardResult(board_url=board_url, anuncios=complete_rows, clicks=page_clicks, truncated=truncated)

    # No reliable public planning feed or licence register has been verified.
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
