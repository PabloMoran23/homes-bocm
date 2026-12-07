"""Read the public Sedipualba notice board and Socovos's notice index."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_ROOT = "https://socovos.sedipualba.es/tablondeanuncios/"
BOARD_CURRENT = BOARD_ROOT + "default.aspx"
BOARD_ARCHIVE = BOARD_CURRENT + "?pub=false"
MUNICIPAL_NOTICES = "https://socovos.es/anuncios/"
USER_AGENT = "homes-municipio-socovos/1.0 (public notice capture)"
PAGE_SELECT = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
MAX_ARCHIVE_PAGES = 100


def _iso_dmy(value: str | None) -> str | None:
    match = re.search(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)", value or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _clean(value: str) -> str:
    return " ".join(value.split())


def parse_board_list(page: str, page_url: str = BOARD_CURRENT) -> list[dict[str, Any]]:
    """Parse one Sedipualba list page without inferring unshown metadata."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.gridview")
    if table is None:
        raise ValueError(f"Not a Sedipualba notice list: {page_url}")
    rows: list[dict[str, Any]] = []
    for row in table.select("tbody tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        cells = row.find_all("td", recursive=False)
        if not link or len(cells) < 3:
            continue
        url = urljoin(page_url, link.get("href", ""))
        ident_match = re.search(r"[?&]id=(\d+)", url)
        title = _clean(cells[2].get_text(" ", strip=True))
        if not ident_match or not title:
            continue
        dates = _clean(cells[1].get_text(" ", strip=True))
        date_values = [_iso_dmy(x) for x in re.findall(r"\d{1,2}/\d{1,2}/\d{4}", dates)]
        doc_id = ident_match.group(1)
        record: dict[str, Any] = {
            "id": f"socovos-sedipualba-{doc_id}",
            "fuente": "sedipualba",
            "sede": "socovos.sedipualba.es",
            "documento_id": doc_id,
            "url": url,
            "titulo": title,
            "fecha_publicacion": date_values[0] if date_values else None,
        }
        if len(date_values) > 1:
            record["fecha_fin"] = date_values[1]
        rows.append(record)
    return rows


def _detail_fields(page: str, record: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    main = soup.select_one(".contenido-conmenu-derecha") or soup
    heading = main.select_one("h2")
    if heading:
        title = _clean(heading.get_text(" ", strip=True))
        if title:
            record["titulo"] = title
    exposed = main.select_one(".fechas-exposicion")
    if exposed:
        text = _clean(exposed.get_text(" ", strip=True))
        dates = [_iso_dmy(x) for x in re.findall(r"\d{1,2}/\d{1,2}/\d{4}", text)]
        if dates:
            record["fecha_publicacion"] = dates[0]
        if len(dates) > 1:
            record["fecha_fin"] = dates[1]
    visible = _clean(main.get_text(" ", strip=True))
    code = re.search(r"C[oó]digo de anuncio:\s*(\d+)", visible, re.I)
    if code:
        record["codigo_anuncio"] = code.group(1)
    docs = []
    for item in main.select(".adjunto"):
        a = item.select_one("a[href]") or item
        href = a.get("href")
        if not href:
            continue
        title = _clean(item.get_text(" ", strip=True))
        docs.append({"titulo": title or None, "url": urljoin(record["url"], href)})
    if docs:
        record["adjuntos"] = docs
    # Keep useful source text, excluding repeated navigation and attachment labels.
    paragraphs = [_clean(x.get_text(" ", strip=True)) for x in main.select("p")]
    paragraphs = [p for p in paragraphs if p and p not in {record.get("titulo"), "Documentos del anuncio"}]
    if paragraphs:
        record["descripcion"] = "\n".join(dict.fromkeys(paragraphs))
    return record


def parse_municipal_notices(page: str, page_url: str = MUNICIPAL_NOTICES) -> list[dict[str, Any]]:
    """Parse the municipality's separately exposed Anuncios index."""
    soup = BeautifulSoup(page, "html.parser")
    main = soup.select_one("#main") or soup.select_one("main") or soup.select_one("#content") or soup
    records: dict[str, dict[str, Any]] = {}
    # This page is a small HTML table, rather than a WordPress post archive.
    # Also handle article-based themes if the municipality changes its layout.
    entries = [(row, row.select_one("a[href]")) for row in main.select("tr")]
    entries.extend((article, article.select_one("h1 a[href], h2 a[href], h3 a[href], a[href]"))
                   for article in main.select("article"))
    for container, a in entries:
        if not a:
            continue
        title = _clean(a.get_text(" ", strip=True))
        url = urljoin(page_url, a.get("href", ""))
        if not title or urlparse(url).scheme not in {"http", "https"}:
            continue
        identity = hashlib.sha256(url.encode()).hexdigest()[:20]
        record = {
            "id": f"socovos-web-anuncios-{identity}",
            "fuente": "socovos.es/anuncios",
            "url": url,
            "url_listado": page_url,
            "titulo": title,
        }
        published = container.select_one("time[datetime]")
        published_value = (published.get("datetime") or "")[:10] if published else None
        if published_value and re.fullmatch(r"\d{4}-\d{2}-\d{2}", published_value):
            record["fecha_publicacion"] = published_value
        records[record["id"]] = record
    return list(records.values())


def _page_options(soup: BeautifulSoup) -> list[str]:
    select = soup.find("select", attrs={"name": PAGE_SELECT})
    if not select:
        return []
    return [str(option.get("value", "")) for option in select.select("option")]


class SocovosAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture current notices plus the public archive exposed by Sedipualba."""

    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://socovos.es")

    @staticmethod
    def parse_board_list(page: str, page_url: str = BOARD_CURRENT):
        return parse_board_list(page, page_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        requested = urlparse(board_url)
        if requested.hostname != "socovos.sedipualba.es":
            raise ValueError(f"Unexpected Socovos board host: {board_url}")
        current_url = urljoin(board_url, "default.aspx") if board_url.endswith("/tablondeanuncios/") else board_url
        archive_url = urljoin(BOARD_ROOT, "default.aspx?pub=false")
        records: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False

        def fetch_list(url: str, page_value: str | None = None, previous: BeautifulSoup | None = None):
            nonlocal pages, truncated
            if page_value is None:
                response = session.get(url, timeout=40)
            else:
                assert previous is not None
                form = previous.find("form", id="aspnetForm")
                if form is None:
                    truncated = True
                    return None
                data = {
                    item.get("name"): item.get("value", "")
                    for item in form.select('input[type="hidden"][name]')
                }
                data.update({"__EVENTTARGET": PAGE_SELECT, "__EVENTARGUMENT": "", PAGE_SELECT: page_value})
                response = session.post(url, data=data, timeout=40)
            response.raise_for_status()
            if urlparse(response.url).hostname != "socovos.sedipualba.es":
                raise ValueError("Notice board redirected outside the official host")
            pages += 1
            return BeautifulSoup(response.content, "html.parser")

        # Current notices list has no pager and exposes the notices in force.
        current_soup = fetch_list(current_url)
        if current_soup is None:
            return BoardResult(board_url, [], pages, True)
        current_html = str(current_soup)
        current_rows = parse_board_list(current_html, current_url)
        if not current_rows:
            raise ValueError("Official current notice list returned no parseable entries")
        for item in current_rows:
            records[item["id"]] = item

        # The public archive is a WebForms list of 30 rows per page. Use its
        # exposed selector and fresh viewstate/event validation on every postback.
        archive_soup = fetch_list(archive_url)
        if archive_soup is None:
            truncated = True
        else:
            options = _page_options(archive_soup)
            if not options:
                # The archive may legitimately be empty only when the page says so.
                if not any(term in archive_soup.get_text(" ", strip=True).lower() for term in ("no hay anuncios", "no se han encontrado", "sin anuncios")):
                    truncated = True
            elif len(options) > MAX_ARCHIVE_PAGES:
                options = options[:MAX_ARCHIVE_PAGES]
                truncated = True
            for idx, option in enumerate(options):
                soup = archive_soup if idx == 0 else fetch_list(archive_url, option, archive_soup)
                if soup is None:
                    truncated = True
                    break
                rows = parse_board_list(str(soup), archive_url)
                if not rows:
                    truncated = True
                    break
                for item in rows:
                    records.setdefault(item["id"], item)
                archive_soup = soup
                # Selector count or selected-page label changes with viewstate;
                # stop if the site silently returned the same page.
                if idx and not any(o.get("value") == option and o.has_attr("selected") for o in soup.find_all("option")):
                    current_ids = {r["id"] for r in rows}
                    if current_ids.issubset({r["id"] for r in records.values()}):
                        # Repeated pages are a gap, not an infinite loop.
                        truncated = True
                        break

        # Enrich every unique notice from its public detail page. Detail failures
        # retain list metadata and mark the overall snapshot partial.
        result: list[dict[str, Any]] = []
        for record in records.values():
            try:
                response = session.get(record["url"], timeout=40)
                response.raise_for_status()
                if urlparse(response.url).hostname != "socovos.sedipualba.es":
                    raise ValueError("Detail redirected outside official host")
                _detail_fields(response.text, record)
            except (requests.RequestException, ValueError):
                truncated = True
            result.append(record)

        # The municipal Anuncios page is a separately exposed public index.
        # Follow its official WordPress pagination when present.
        page_url = MUNICIPAL_NOTICES
        seen_pages: set[str] = set()
        while page_url and page_url not in seen_pages:
            seen_pages.add(page_url)
            try:
                response = session.get(page_url, timeout=40)
                response.raise_for_status()
                if urlparse(response.url).hostname != "socovos.es":
                    raise ValueError("Municipal notices redirected outside socovos.es")
                posts = parse_municipal_notices(response.text, response.url)
                pages += 1
                for post in posts:
                    if not any(row.get("url") == post["url"] for row in result):
                        result.append(post)
                soup = BeautifulSoup(response.content, "html.parser")
                next_link = soup.select_one("a.next.page-numbers[href], a[rel=next][href]")
                page_url = urljoin(response.url, next_link["href"]) if next_link else ""
            except (requests.RequestException, ValueError):
                truncated = True
                break
        if page_url and page_url in seen_pages:
            truncated = True
        return BoardResult(board_url, result, pages, truncated)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable municipal planning feed verified"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
