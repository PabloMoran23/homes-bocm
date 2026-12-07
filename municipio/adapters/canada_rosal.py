"""Public announcement board adapter for Cañada Rosal (Sevilla)."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.canadarosal.es/tablon-1.0/do/entradaPublica?ine=41901"
ARCHIVE_URL = "https://www.canadarosal.es/es/ayuntamiento/bandos-y-comunicados/"
USER_AGENT = "homes-municipio-canada-rosal/1.0"
MAX_PAGES = 1000
ARCHIVE_PAGE_SIZE = 10
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2})(?::(\d{2}))?)?$")
_PERIOD = re.compile(r"(\d{1,2}/\d{1,2}/\d{4})\s*-\s*(\d{1,2}/\d{1,2}/\d{4})")


def _date(value: str) -> str | None:
    match = _DMY.match(value.strip())
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _cell_text(row, index: int) -> str:
    cells = row.find_all("td", recursive=False)
    return cells[index].get_text(" ", strip=True) if len(cells) > index else ""


def _stable_page_url(url: str) -> str:
    parsed = urlparse(url)
    path = re.sub(r";jsessionid=[^/?;]+", "", parsed.path, flags=re.I)
    return urlunparse(parsed._replace(path=path))


def parse_board_page(page_html: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one official listing page and its next numbered page, if any."""
    soup = BeautifulSoup(page_html, "html.parser")
    table = soup.select_one("table.tablaGrid")
    if table is None:
        raise ValueError(f"Not a Cañada Rosal electronic board page: {page_url}")

    records: list[dict[str, Any]] = []
    for row in table.select("tr.odd, tr.even"):
        ine = _cell_text(row, 0)
        reference = _cell_text(row, 1)
        category = _cell_text(row, 2)
        document_path = _cell_text(row, 3)
        title = _cell_text(row, 5)
        procedure = _cell_text(row, 6)
        published_text = _cell_text(row, 7)
        permanent_id = _cell_text(row, 9)
        expires_text = _cell_text(row, 10)
        if ine != "41901" or not reference or not title:
            continue

        document_url = urljoin(page_url, document_path) if document_path else page_url
        permanent_url = None
        if permanent_id and re.fullmatch(r"[a-fA-F0-9]{64,}", permanent_id):
            permanent_url = urljoin(
                page_url,
                "/tablon-1.0/servlet/obtenerDocumentoUrlPermanente?" + urlencode({"pid": permanent_id}),
            )
        rows = row.find_all("td", recursive=False)
        description = rows[5].get_text(" ", strip=True) if len(rows) > 5 else ""
        published = _date(published_text)
        expiry = _date(expires_text)
        identity = f"41901|{reference}"
        records.append(
            {
                "id": "canada-rosal-tablon-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
                "fuente": "tablon_municipal",
                "sede": "sede.canadarosal.es",
                "referencia": reference,
                "expediente": reference,
                "titulo": title,
                "categoria": category or None,
                "procedimiento": procedure or None,
                "descripcion": description or None,
                "fecha_publicacion": published,
                "fecha_fin": expiry,
                "fecha_publicacion_texto": published_text or None,
                "fecha_fin_texto": expires_text or None,
                "url": document_url,
                "url_permanente": permanent_url,
                "url_listado": _stable_page_url(page_url),
                "adjuntos": [{"titulo": title, "url": document_url}] if document_path else [],
            }
        )

    current_page = 1
    try:
        current_page = int(parse_qs(urlparse(page_url).query).get("d-16544-p", ["1"])[0])
    except (TypeError, ValueError):
        pass
    next_links: list[tuple[int, str]] = []
    for anchor in soup.select("a[href]"):
        href = anchor.get("href", "")
        if "d-16544-p=" not in href:
            continue
        candidate = urljoin(page_url, href)
        if urlparse(candidate).netloc.lower() != "sede.canadarosal.es":
            continue
        try:
            number = int(parse_qs(urlparse(href).query).get("d-16544-p", [""])[0])
        except ValueError:
            continue
        if number > current_page:
            next_links.append((number, candidate))
    next_url = min(next_links, key=lambda item: item[0])[1] if next_links else None
    return records, next_url


def crawl_board(
    board_url: str,
    fetch_page: Callable[[str], str],
    *,
    max_pages: int = MAX_PAGES,
) -> BoardResult:
    """Read every accessible page, preserving rows if a later page fails."""
    current = board_url
    seen_urls: set[str] = set()
    seen_ids: set[str] = set()
    records: list[dict[str, Any]] = []
    pages = 0
    page_requests = 0
    truncated = False
    while current:
        if current in seen_urls:
            truncated = True
            break
        if pages >= max_pages:
            truncated = True
            break
        seen_urls.add(current)
        page_requests += 1
        try:
            page_html = fetch_page(current)
            rows, next_url = parse_board_page(page_html, current)
        except Exception:
            if pages == 0:
                raise
            truncated = True
            break
        pages += 1
        new_rows = [row for row in rows if row["id"] not in seen_ids]
        if rows and not new_rows:
            truncated = True
            break
        for row in new_rows:
            seen_ids.add(row["id"])
            records.append(row)
        current = next_url
    return BoardResult(board_url=board_url, anuncios=records, clicks=max(0, page_requests - 1), truncated=truncated)


def parse_archive_page(page_html: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse the municipality's official Bandos y Comunicados archive page."""
    soup = BeautifulSoup(page_html, "html.parser")
    listing = soup.select_one("div.listado.tablon")
    if listing is None:
        raise ValueError(f"Not a Cañada Rosal municipal notices archive page: {page_url}")
    records: list[dict[str, Any]] = []
    for item in listing.select("div.item"):
        anchor = item.select_one("h3 a[href]")
        if anchor is None:
            continue
        detail_url = urljoin(page_url, anchor["href"])
        if urlparse(detail_url).netloc.lower() != "www.canadarosal.es":
            continue
        title = anchor.get_text(" ", strip=True)
        period_text = next((p.get_text(" ", strip=True) for p in item.select("p") if _PERIOD.search(p.get_text(" ", strip=True))), "")
        period = _PERIOD.search(period_text)
        slug = urlparse(detail_url).path.rstrip("/").rsplit("/", 1)[-1]
        identity = f"www.canadarosal.es|{slug}"
        records.append(
            {
                "id": "canada-rosal-bandos-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
                "fuente": "bandos_comunicados_municipal",
                "sede": "www.canadarosal.es",
                "titulo": title,
                "categoria": "Bandos y Comunicados",
                "referencia": slug,
                "url": detail_url,
                "url_listado": page_url,
                "periodo_exposicion_texto": period_text or None,
                "fecha_inicio_exposicion": _date(period.group(1)) if period else None,
                "fecha_fin_exposicion": _date(period.group(2)) if period else None,
                "descripcion": None,
                "adjuntos": [],
            }
        )

    current_page = 1
    try:
        current_page = int(parse_qs(urlparse(page_url).query).get("page", ["1"])[0])
    except (TypeError, ValueError):
        pass
    next_links: list[tuple[int, str]] = []
    for anchor in soup.select("a[href]"):
        candidate = urljoin(page_url, anchor["href"])
        if urlparse(candidate).netloc.lower() != "www.canadarosal.es":
            continue
        try:
            number = int(parse_qs(urlparse(candidate).query).get("page", [""])[0])
        except ValueError:
            continue
        if number > current_page and "/bandos-y-comunicados/" in urlparse(candidate).path:
            next_links.append((number, candidate))
    next_url = min(next_links, key=lambda item: item[0])[1] if next_links else None
    # Some official responses intermittently omit the pagination controls while
    # still returning a full ten-card page. Continue to the observed next page;
    # a repeated result is detected and marked truncated by crawl_archive.
    if next_url is None and len(records) >= ARCHIVE_PAGE_SIZE:
        parsed = urlparse(page_url)
        path = parsed.path if parsed.path.endswith("index.html") else parsed.path.rstrip("/") + "/index.html"
        next_url = urlunparse(parsed._replace(path=path, query=urlencode({"page": current_page + 1})))
    return records, next_url


def crawl_archive(
    archive_url: str,
    fetch_page: Callable[[str], str],
    *,
    max_pages: int = MAX_PAGES,
) -> BoardResult:
    """Read archive pagination and detail pages; keep records when a detail fails."""
    current = archive_url
    seen_urls: set[str] = set()
    seen_ids: set[str] = set()
    records: list[dict[str, Any]] = []
    pages = 0
    page_requests = 0
    truncated = False
    while current:
        if current in seen_urls or pages >= max_pages:
            truncated = True
            break
        seen_urls.add(current)
        page_requests += 1
        try:
            page_html = fetch_page(current)
            rows, next_url = parse_archive_page(page_html, current)
        except Exception:
            if pages == 0:
                raise
            truncated = True
            break
        pages += 1
        new_rows = [row for row in rows if row["id"] not in seen_ids]
        if rows and not new_rows:
            truncated = True
            break
        for row in new_rows:
            seen_ids.add(row["id"])
            try:
                detail_html = fetch_page(row["url"])
                detail = BeautifulSoup(detail_html, "html.parser")
                detail_text = detail.select_one(".detail-p")
                row["descripcion"] = detail_text.get_text(" ", strip=True) if detail_text else None
                assets: dict[str, dict[str, str]] = {}
                for anchor in detail.select("main a[href]"):
                    href = anchor.get("href", "")
                    asset_url = urljoin(row["url"], href)
                    if urlparse(asset_url).netloc.lower() != "www.canadarosal.es" or "/export/" not in urlparse(asset_url).path:
                        continue
                    assets.setdefault(asset_url, {"titulo": anchor.get_text(" ", strip=True) or row["titulo"], "url": asset_url})
                row["adjuntos"] = list(assets.values())
            except Exception:
                truncated = True
            records.append(row)
        current = next_url
    return BoardResult(board_url=archive_url, anuncios=records, clicks=max(0, page_requests - 1), truncated=truncated)


class CanadaRosalAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sede.canadarosal.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})

        def fetch_page(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            return response.text

        source_errors: list[str] = []
        try:
            board_result = crawl_board(board_url, fetch_page)
        except Exception as exc:
            board_result = BoardResult(board_url=board_url, anuncios=[], clicks=0, truncated=True)
            source_errors.append(f"electronic board: {type(exc).__name__}: {exc}")
        try:
            archive_result = crawl_archive(ARCHIVE_URL, fetch_page)
        except Exception as exc:
            archive_result = BoardResult(board_url=ARCHIVE_URL, anuncios=[], clicks=0, truncated=True)
            source_errors.append(f"municipal archive: {type(exc).__name__}: {exc}")
        union: dict[str, dict[str, Any]] = {}
        for record in [*board_result.anuncios, *archive_result.anuncios]:
            record["fuente_original"] = (
                "bandos_comunicados_municipal"
                if record.get("url_listado", "").startswith(ARCHIVE_URL)
                else "tablon_electronico_municipal"
            )
            union.setdefault(record["id"], record)
        result = BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=board_result.clicks + archive_result.clicks,
            truncated=board_result.truncated or archive_result.truncated,
        )
        if source_errors:
            result.source_errors = source_errors
        return result

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No reliable live planning project register verified")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
