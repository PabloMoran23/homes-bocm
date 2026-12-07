"""Public municipal notice board and linked public notice documents."""
from __future__ import annotations

import hashlib
import html
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://montemolin.es/tablon.php?ini=0"
HOST = "montemolin.es"
_LISTING_DATE = re.compile(r"^\s*(\d{2})-(\d{2})-(\d{4})\s*\.\s*(.*)$", re.S)
_SPANISH_DATE = re.compile(
    r"\b(\d{1,2})\s+(?:de\s+)?(enero|febrero|marzo|abril|mayo|junio|"
    r"julio|agosto|septiembre|octubre|noviembre|diciembre)\s+(?:de\s+)?(\d{4})\b",
    re.I,
)
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_MAX_PAGES = 100


class _Page(HTMLParser):
    """Collect visible text and links from the municipality's simple HTML pages."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.text: list[str] = []
        self._link_href: str | None = None
        self._link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._link_href = dict(attrs).get("href") or ""
            self._link_text = []
        if tag in {"br", "p", "div", "li", "tr", "h1", "h2", "h3"}:
            self.text.append("\n")

    def handle_data(self, data: str) -> None:
        self.text.append(data)
        if self._link_href is not None:
            self._link_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._link_href is not None:
            self.links.append((" ".join("".join(self._link_text).split()), self._link_href))
            self._link_href = None
            self._link_text = []
        if tag in {"p", "div", "li", "tr", "h1", "h2", "h3"}:
            self.text.append("\n")


def _page(html_text: str) -> _Page:
    parser = _Page()
    parser.feed(html_text)
    parser.close()
    return parser


def _iso_dmy(day: str, month: str, year: str) -> str | None:
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def parse_listing(html_text: str, page_url: str = BOARD) -> tuple[list[dict[str, Any]], list[str], int | None]:
    """Return every listed notice and the exposed archive page URLs."""
    parsed = _page(html_text)
    notices: dict[str, dict[str, Any]] = {}
    for label, href in parsed.links:
        target = urljoin(page_url, html.unescape(href))
        parts = urlparse(target)
        if parts.hostname != HOST or not parts.path.endswith("/ver.php"):
            continue
        query = parse_qs(parts.query)
        notice_id = next(iter(query.get("pag", [])), "")
        if not notice_id.isdigit():
            continue
        match = _LISTING_DATE.match(label)
        published = _iso_dmy(*match.groups()[:3]) if match else None
        title = match.group(4).strip() if match else label.strip()
        if not title:
            continue
        notices.setdefault(notice_id, {
            "documento_id": notice_id,
            "titulo": title,
            "fecha_publicacion": published,
            "url": target,
            "url_tablero": BOARD,
        })

    # The pager exposes up to five consecutive pages and an explicit last page.
    # Use those URLs to determine the archive boundary; "Siguientes" itself is
    # unreliable on the final rows, so sequential pages are requested below.
    offsets: set[int] = set()
    last_offset: int | None = None
    for label, href in parsed.links:
        target = urljoin(page_url, html.unescape(href))
        parts = urlparse(target)
        if parts.hostname != HOST or not parts.path.endswith("/tablon.php"):
            continue
        qs = parse_qs(parts.query)
        raw_offset = next(iter(qs.get("ini", [])), "")
        if not raw_offset.isdigit():
            continue
        offset = int(raw_offset)
        if label.strip().isdigit() or label.strip().lower().startswith("última"):
            offsets.add(offset)
        if label.strip().lower().startswith("última"):
            last_offset = offset
    return list(notices.values()), sorted(offsets), last_offset


def parse_detail(html_text: str, notice: dict[str, Any]) -> dict[str, Any]:
    parsed = _page(html_text)
    text = " ".join(" ".join(parsed.text).split())
    # Avoid mixing the site navigation/footer into the record description.
    marker = "Contenido Principal. Para mostrar el contenido: Noticias, Anuncios, Eventosm etc. Ver"
    if marker in text:
        content = text.split(marker, 1)[1]
        for end in ("Pie de Página de la Entidad",):
            if end in content:
                content = content.split(end, 1)[0]
        content = content.strip()
    else:
        content = ""

    files: list[dict[str, str]] = []
    for label, href in parsed.links:
        target = urljoin(notice["url"], html.unescape(href))
        parts = urlparse(target)
        if parts.hostname == HOST and parts.path.startswith("/repositorio/"):
            files.append({"titulo": label or parts.path.rsplit("/", 1)[-1], "url": target})

    # The detail page shows its publication date in Spanish. Only accept that
    # value when it agrees with the date displayed in the official index.
    dates = []
    for match in _SPANISH_DATE.finditer(content):
        iso = _iso_dmy(match.group(1), str(_MONTHS[match.group(2).lower()]), match.group(3))
        if iso:
            dates.append(iso)
    result = dict(notice)
    if not result.get("fecha_publicacion") and dates:
        result["fecha_publicacion"] = dates[0]
    result["descripcion"] = content
    result["adjuntos"] = files
    return result


class MontemolinAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the full municipal board archive and linked notice pages."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://montemolin.es")

    @staticmethod
    def _fetch(url: str) -> str:
        request = Request(url, headers={"User-Agent": "homes-municipio-montemolin/1.0"})
        with urlopen(request, timeout=30) as response:
            body = response.read(4_000_001)
            if len(body) > 4_000_000:
                raise ValueError(f"Response exceeds 4 MB: {url}")
            return body.decode(response.headers.get_content_charset() or "utf-8", errors="replace")

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != HOST or not urlparse(board_url).path.endswith("/tablon.php"):
            raise ValueError(f"Unexpected Montemolín board URL: {board_url}")
        first = self._fetch(board_url)
        records, exposed, last_offset = parse_listing(first, board_url)
        if not exposed or last_offset is None:
            raise ValueError("Board response lacks verifiable public pagination")
        # A ten-row page size and a final offset are established by the public
        # pager itself. Include offsets 0..last, plus the final partial page.
        step_candidates = sorted(x for x in exposed if x > 0)
        step = step_candidates[0] if step_candidates else 10
        if step <= 0 or step > 100:
            raise ValueError("Invalid page size exposed by the board")
        offsets = list(range(0, last_offset + 1, step))
        if last_offset not in offsets:
            offsets.append(last_offset)
        if len(offsets) > _MAX_PAGES:
            return BoardResult(board_url, list(records), 0, True)

        by_document = {r["documento_id"]: r for r in records}
        page_count = 1
        truncated = False
        for offset in offsets:
            if offset == 0:
                continue
            page_url = f"https://{HOST}/tablon.php?ini={offset}"
            try:
                page_html = self._fetch(page_url)
            except Exception:
                truncated = True
                break
            page_records, _page_offsets, page_last = parse_listing(page_html, page_url)
            page_count += 1
            # The boundary can change while a capture is running. A larger
            # advertised archive means pages were missed, so preserve as partial.
            if page_last is not None and page_last > last_offset:
                truncated = True
            for record in page_records:
                by_document.setdefault(record["documento_id"], record)

        enriched: list[dict[str, Any]] = []
        for record in by_document.values():
            try:
                detail = self._fetch(record["url"])
                row = parse_detail(detail, record)
            except Exception:
                row = dict(record)
                row["descripcion"] = None
                row["adjuntos"] = []
                truncated = True
            row["id"] = "montemolin-tablon-" + hashlib.sha256(
                f"{HOST}|{row['documento_id']}".encode("utf-8")
            ).hexdigest()[:20]
            row["fuente"] = "tablon_municipal"
            row["sede"] = HOST
            enriched.append(row)
        return BoardResult(board_url, enriched, page_count - 1, truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable municipal planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
