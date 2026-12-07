"""Public Láncara notice board on the official EidoLocal sede."""
from __future__ import annotations

import hashlib
import html
import json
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

BOARD_URL = "https://lancara.sedelectronica.gal/board"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_WICKET = re.compile(r"wicketAjaxGet\(\s*['\"]([^'\"]+)['\"]", re.I)


def _iso(value: str) -> str | None:
    match = _DATE.search(value)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_notices(page: str, board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse all rows without category/date/subject filtering."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    # AJAX pages contain row fragments rather than the enclosing table.
    for tr in soup.select("table.AdvertisementBoardListPanel tbody tr, tr"):
        title_cell = tr.select_one("td.class_name")
        link = title_cell.select_one("a[href]") if title_cell else None
        title = link.get("title", "").strip() if link else ""
        if not title and link:
            title = link.get_text(" ", strip=True)
        if not title or not link:
            continue
        url = urljoin(board_url, link.get("href", ""))
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != urlparse(board_url).hostname:
            continue
        match = re.search(r"/preview-document/([0-9a-f-]{36})(?:$|[?#])", parsed.path + ("?" + parsed.query if parsed.query else ""), re.I)
        if not match:
            continue
        doc_id = match.group(1).lower()
        def cell(css: str) -> str | None:
            found = tr.select_one(f"td.{css}")
            value = found.get_text(" ", strip=True) if found else ""
            return value or None
        publication = _iso(cell("class_dateFrom") or "")
        record = {
            "id": "lancara-eidolocal-" + hashlib.sha256(f"lancara.sedelectronica.gal|{doc_id}".encode()).hexdigest()[:24],
            "documento_id": doc_id,
            "titulo": title,
            "url": url,
            "fuente_url": board_url,
            "expediente": cell("class_folderCode"),
            "procedimiento": cell("class_folderName"),
            "categoria": cell("class_boardCategory"),
            "descripcion": cell("class_description"),
        }
        if publication:
            record["fecha_publicacion"] = publication
        rows[record["id"]] = record
    return list(rows.values())


def _more_url(page: str, base_url: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    for button in soup.select("button"):
        if button.get_text(" ", strip=True).lower() in {"máis", "mais", "mostrar máis", "mostrar mas"}:
            match = _WICKET.search(button.get("onclick", ""))
            if match:
                return urljoin(base_url, html.unescape(match.group(1)))
    return None


def _ajax_fragment(response_text: str) -> str:
    # Wicket responses are XML whose <component> text contains escaped HTML.
    if "<ajax-response" not in response_text:
        return response_text
    fragments = []
    for component in re.finditer(r"<component\b[^>]*>(.*?)</component>", response_text, re.I | re.S):
        value = component.group(1).strip()
        if value.startswith("<![CDATA[") and value.endswith("]]>" ):
            value = value[9:-3]
        fragments.append(html.unescape(value))
    return "\n".join(fragments)


class LancaraAyuntamientoAdapter(AyuntamientoAdapter):
    """EidoLocal list reader. All public board records are retained."""

    MAX_PAGES = 100

    def read_anuncios(self, board_url: str) -> BoardResult:
        return self.read_board(board_url)

    @classmethod
    def read_board(
        cls, board_url: str, *, fetch: Callable[[str, dict[str, str]], str] | None = None,
        max_pages: int | None = None, delay_s: float = 0.25,
    ) -> BoardResult:
        if urlparse(board_url).hostname != "lancara.sedelectronica.gal":
            raise ValueError("Unexpected official board host")
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-lancara/1.0"})
        def request(url: str, headers: dict[str, str] | None = None) -> str:
            if fetch:
                return fetch(url, headers or {})
            response = session.get(url, headers=headers or {}, timeout=35)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(board_url).hostname:
                raise ValueError("Board redirected outside official host")
            return response.text

        first = request(board_url)
        if "AdvertisementBoardListPanel" not in first:
            raise ValueError("Response does not contain the official notice board")
        by_id = {row["id"]: row for row in parse_notices(first, board_url)}
        if not by_id:
            raise ValueError("Official board returned no parsed records; empty state is unverified")
        more = _more_url(first, board_url)
        seen: set[str] = set()
        pages = 0
        truncated = False
        limit = max_pages if max_pages is not None else cls.MAX_PAGES
        while more:
            if more in seen or pages >= limit:
                truncated = True
                break
            seen.add(more)
            if delay_s:
                time.sleep(delay_s)
            try:
                payload = request(more, {"Wicket-Ajax": "true", "Accept": "text/xml"})
            except Exception:
                truncated = True
                break
            pages += 1
            fragment = _ajax_fragment(payload)
            page_rows = parse_notices(fragment, board_url)
            if not page_rows:
                truncated = True
                break
            before = len(by_id)
            by_id.update({row["id"]: row for row in page_rows})
            next_more = _more_url(fragment, board_url)
            if len(by_id) == before and next_more == more:
                truncated = True
                break
            more = next_more
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=pages, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "status": "ok"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
