"""Public notice capture for Baños de Molgas (Sede + municipal notice mirrors)."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urldefrag, urljoin, urlparse, urlunparse, parse_qsl, urlencode

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://concellodemolgas.sedelectronica.gal/board"
NOTICE_SOURCES = (
    ("bandos", "https://concellodemolgas.gal/descargas/", "Bandos"),
    ("empleo-publico", "https://concellodemolgas.gal/emprego-publico/", "Emprego público"),
    ("noticias", "https://concellodemolgas.gal/noticias/", "Noticias"),
)
USER_AGENT = "homes-municipio-anuncios/1.0"
MAX_PAGES_PER_SOURCE = 100
_DMY = re.compile(r"(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](\d{4})(?!\d)")
_MONTHS = {
    "ene": 1, "enero": 1, "jan": 1, "january": 1,
    "feb": 2, "febrero": 2, "february": 2,
    "mar": 3, "marzo": 3, "march": 3,
    "abr": 4, "abril": 4, "apr": 4, "april": 4,
    "may": 5, "mayo": 5,
    "jun": 6, "junio": 6, "june": 6,
    "jul": 7, "julio": 7, "july": 7,
    "ago": 8, "agosto": 8, "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "septiembre": 9, "september": 9,
    "oct": 10, "octubre": 10, "october": 10,
    "nov": 11, "noviembre": 11, "november": 11,
    "dic": 12, "diciembre": 12, "dec": 12, "december": 12,
}


def _canonical(url: str) -> str:
    parts = urlparse(urldefrag(url)[0])
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k not in {"tmstv", "_", "cache"}]
    return urlunparse((parts.scheme.lower(), parts.netloc.lower(), parts.path, "", urlencode(query), ""))


def _iso(text: str) -> str | None:
    m = _DMY.search(text or "")
    if m:
        try:
            return datetime(int(m.group(3)), int(m.group(2)), int(m.group(1))).date().isoformat()
        except ValueError:
            pass
    month = re.search(r"(?i)\b([a-záéíóúñ]+)\.?\s+(\d{1,2}),?\s+(\d{4})\b", text or "")
    if month:
        number = _MONTHS.get(month.group(1).lower()[:4], _MONTHS.get(month.group(1).lower()))
        if number:
            try:
                return datetime(int(month.group(3)), number, int(month.group(2))).date().isoformat()
            except ValueError:
                return None
    return None


def _text(node: Any) -> str:
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)) if node else ""


def parse_board_page(html: str, page_url: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    fields = {
        "class_name": "titulo", "class_folderCode": "expediente",
        "class_folderName": "procedimiento", "class_boardCategory": "categoria",
        "class_description": "descripcion", "class_dateFrom": "fecha_publicacion",
        "class_startDate": "fecha_publicacion", "class_endDate": "fecha_fin",
        "class_dateTo": "fecha_fin",
    }
    found: dict[str, dict[str, Any]] = {}
    for tr in soup.select("table.AdvertisementBoardListPanel tbody tr"):
        cells = {key: _text(cell) for key, cell in ((cell.get("class", [""])[0], cell) for cell in tr.select("td[class]"))}
        title = cells.get("class_name", "")
        if not title:
            continue
        record: dict[str, Any] = {}
        for css, key in fields.items():
            if cells.get(css) and key not in record:
                record[key] = cells[css]
        for key in ("fecha_publicacion", "fecha_fin"):
            if key in record:
                record[key] = _iso(record[key])
        link = tr.select_one('a[href*="/preview-document/"]')
        target = urljoin(page_url, link["href"]) if link else page_url
        match = re.search(r"/preview-document/([0-9a-f-]{36})", target, re.I)
        doc_id = match.group(1).lower() if match else None
        source_id = doc_id or hashlib.sha256(f"{record.get('expediente')}|{title}|{record.get('fecha_publicacion')}".encode()).hexdigest()[:24]
        identity = hashlib.sha256(f"concellodemolgas.sedelectronica.gal|{source_id}".encode()).hexdigest()[:24]
        found.setdefault(f"molgas-board-{identity}", {
            "id": f"molgas-board-{identity}", "fuente": "sede_municipal",
            "sede": "concellodemolgas.sedelectronica.gal", "documento_id": doc_id,
            "source_url": page_url, "url": target, **record,
        })
    return list(found.values())


def parse_municipal_page(html: str, page_url: str, source: str, category: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one of the municipal site's dedicated downloadable notice lists."""
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("#main-content") or soup
    rows: dict[str, dict[str, Any]] = {}
    for anchor in main.select('a[href*="/download/"], a[href*="/wp-content/uploads/"]'):
        title = _text(anchor)
        target = urljoin(page_url, anchor.get("href", ""))
        parsed = urlparse(target)
        if parsed.hostname not in {"concellodemolgas.gal", "www.concellodemolgas.gal"}:
            continue
        if not title:
            title = (anchor.get("title") or "").strip()
        if not title:
            continue
        canonical = _canonical(target)
        identity = hashlib.sha256(f"{source}|{canonical}".encode()).hexdigest()[:24]
        container = anchor.find_parent(["li", "article", "div", "p"]) or anchor.parent
        context = _text(container)
        date = _iso(context)
        rows.setdefault(identity, {
            "id": f"molgas-{source}-{identity}",
            "fuente": "web_municipal",
            "sede": "concellodemolgas.gal",
            "source_list": source,
            "source_url": page_url,
            "url": canonical,
            "titulo": title,
            "categoria": category,
            "fecha_publicacion": date,
            "descripcion": context if context != title else None,
        })

    if source == "noticias":
        articles = main.select("article.et_pb_post") or main.select("article")
        for article in articles:
            heading = article.select_one("h1 a[href], h2 a[href], h3 a[href]")
            if not heading:
                continue
            title = _text(heading)
            target = _canonical(urljoin(page_url, heading.get("href", "")))
            if not title or urlparse(target).hostname not in {"concellodemolgas.gal", "www.concellodemolgas.gal"}:
                continue
            identity = hashlib.sha256(f"noticias|{target}".encode()).hexdigest()[:24]
            date_node = article.select_one("time[datetime], .published")
            date = None
            if date_node:
                raw_date = date_node.get("datetime") or _text(date_node)
                date = raw_date[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", raw_date) else _iso(raw_date)
            description_node = article.select_one(".post-content-inner, .entry-content")
            description = _text(description_node) or None
            rows.setdefault(identity, {
                "id": f"molgas-noticias-{identity}",
                "fuente": "web_municipal", "sede": "concellodemolgas.gal",
                "source_list": "noticias", "source_url": page_url, "url": target,
                "titulo": title, "categoria": "Noticias", "fecha_publicacion": date,
                "descripcion": description,
            })

    next_url = None
    for anchor in soup.select('a[rel~="next"][href], a[href]'):
        label = _text(anchor).lower()
        href = urljoin(page_url, anchor.get("href", ""))
        if anchor.get("rel") and "next" in anchor.get("rel", []):
            next_url = href
            break
        if any(token in label for token in ("entradas más antiguas", "entradas anteriores", "seguinte", "next")):
            next_url = href
            break
    return list(rows.values()), next_url


class BanosDeMolgasAyuntamientoAdapter(AyuntamientoAdapter):
    """Reader for the municipal e-board and the municipality's dedicated lists."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://concellodemolgas.gal")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    @staticmethod
    def _checked_get(session: requests.Session, url: str) -> str:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        if urlparse(response.url).hostname not in {"concellodemolgas.sedelectronica.gal", "concellodemolgas.gal", "www.concellodemolgas.gal"}:
            raise ValueError(f"Unexpected redirect outside official municipal sites: {response.url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        all_rows: dict[str, dict[str, Any]] = {}
        pages_visited: list[str] = []
        truncated = False
        clicks = 0

        # The e-board is public and renders all current rows in its table. It
        # also supports standard linked pagination if the provider enables it.
        try:
            pending = [board_url]
            seen: set[str] = set()
            while pending:
                current = pending.pop(0)
                canonical_page = _canonical(current)
                if canonical_page in seen:
                    truncated = True
                    continue
                if len(seen) >= MAX_PAGES_PER_SOURCE:
                    truncated = True
                    break
                seen.add(canonical_page)
                page = self._checked_get(self.session, current)
                pages_visited.append(current)
                soup = BeautifulSoup(page, "html.parser")
                table = soup.select_one("table.AdvertisementBoardListPanel")
                if table is None:
                    raise ValueError(f"Official board page lacks its notice table: {current}")
                for row in parse_board_page(page, current):
                    all_rows.setdefault(row["id"], row)
                next_links = []
                for anchor in soup.select('a[rel~="next"][href], a[href]'):
                    label = _text(anchor).lower()
                    if (anchor.get("rel") and "next" in anchor.get("rel", [])) or any(x in label for x in ("seguinte", "siguiente", "next", "mostrar máis", "mostrar más")):
                        target = urljoin(current, anchor["href"])
                        if urlparse(target).hostname == urlparse(board_url).hostname:
                            next_links.append(target)
                for target in next_links:
                    if _canonical(target) not in seen:
                        pending.append(target)
                clicks += bool(next_links)
        except Exception:
            # Do not publish a complete snapshot when an advertised source or
            # page failed. The runner still writes records already collected.
            truncated = True

        # Municipal website mirrors carry older bandos and employment notices
        # that are not exposed in the currently active e-board.
        for source, start_url, category in NOTICE_SOURCES:
            current = start_url
            seen: set[str] = set()
            page_number = 0
            while current:
                canonical_page = _canonical(current)
                if canonical_page in seen or page_number >= MAX_PAGES_PER_SOURCE:
                    truncated = True
                    break
                seen.add(canonical_page)
                try:
                    page = self._checked_get(self.session, current)
                    pages_visited.append(current)
                except Exception:
                    truncated = True
                    break
                rows, next_url = parse_municipal_page(page, current, source, category)
                for row in rows:
                    all_rows.setdefault(row["id"], row)
                page_number += 1
                if next_url and _canonical(next_url) in seen:
                    truncated = True
                    break
                current = next_url
                if current:
                    clicks += 1

        self.pages_visited = pages_visited
        return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified municipal planning publication feed; the Sede Urbanismo e Vivenda page lists application procedures only.")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register.")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "coverage": reason}
