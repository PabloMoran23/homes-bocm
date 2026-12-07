"""Public Binaced notice boards (Sedipualba and the municipal web archive)."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from typing import Any
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

SEDIPUALBA_BOARD = "https://binaced.sedipualba.es/tablondeanuncios/default.aspx"
SEDIPUALBA_ARCHIVE = SEDIPUALBA_BOARD + "?pub=false"
SEDIPUALBA_RSS = "https://binaced.sedipualba.es/tablondeanuncios/tablon_rss.aspx"
MUNICIPAL_BOARD = "https://www.binaced.es/tabl%C3%B3n-de-anuncios"
LEGACY_GESTIONA = "https://binaced.sedelectronica.es/board/"
USER_AGENT = "homes-municipio-binaced/1.0"
_DMY = re.compile(r"(?<!\d)(\d{1,2})[./·-](\d{1,2})[./·-](\d{4})(?!\d)")
_MONTHS = {name: index for index, name in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1
)}


def _iso(text: str | None) -> str | None:
    match = _DMY.search(text or "")
    if not match:
        return None
    try:
        return date(*(int(value) for value in (match[3], match[2], match[1]))).isoformat()
    except ValueError:
        return None


def _documented_date(text: str) -> str | None:
    parsed = _iso(text)
    if parsed:
        return parsed
    match = re.search(r"\b(\d{1,2})\s+(?:de\s+)?(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+(?:de\s+)?(\d{4})\b", text, re.I)
    if not match:
        return None
    try:
        return date(int(match.group(3)), _MONTHS[match.group(2).lower()], int(match.group(1))).isoformat()
    except ValueError:
        return None


def _identity(source: str, document: str) -> str:
    digest = hashlib.sha256(f"{source}|{document}".encode()).hexdigest()[:24]
    return f"binaced-{source}-{digest}"


def _clean(text: str) -> str:
    return " ".join(text.split())


def parse_sedipualba_listing(page: str, base_url: str = SEDIPUALBA_BOARD) -> list[dict[str, Any]]:
    """Extract every linked notice row from one public Sedipualba listing page."""
    soup = BeautifulSoup(page, "html.parser")
    found: dict[str, dict[str, Any]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(base_url, anchor.get("href", ""))
        parsed = urlparse(href)
        match = re.search(r"/tablondeanuncios/anuncio\.aspx\?id=(\d+)", parsed.path + "?" + parsed.query, re.I)
        if not match or parsed.hostname != "binaced.sedipualba.es":
            continue
        doc_id = match.group(1)
        row = anchor.find_parent("tr")
        cells = [_clean(cell.get_text(" ", strip=True)) for cell in row.select("td")] if row else []
        title = _clean(anchor.get_text(" ", strip=True))
        # Sedipualba sometimes renders the title as a linked image with no text.
        if not title:
            title = _clean(anchor.get("title", ""))
        if len(cells) >= 3 and cells[-1] and title.casefold() == "haga clic aquí para ver el anuncio":
            title = cells[-1]
        rec: dict[str, Any] = {
            "id": _identity("sedipualba", doc_id),
            "fuente": "sedipualba",
            "fuente_tablero": "sedipualba",
            "documento_id": doc_id,
            "url": href,
            "url_fuente": base_url,
            "titulo": title,
        }
        if cells:
            # Source table columns are date/exposure period/title. Keep the
            # original cells as well as explicitly documented ISO dates.
            period = cells[1] if len(cells) > 1 else cells[0]
            dates = list(_DMY.finditer(period))
            if dates:
                rec["fecha_publicacion"] = _iso(dates[0].group(0))
            if len(dates) > 1:
                rec["fecha_fin"] = _iso(dates[1].group(0))
            rec["celdas"] = cells
        found.setdefault(rec["id"], rec)
    return list(found.values())


def parse_municipal_listing(page: str, base_url: str = MUNICIPAL_BOARD) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one portal listing page and return its next-page URL if present."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select('a[href*="/content/id/"]'):
        href = urljoin(base_url, anchor["href"])
        parsed = urlparse(href)
        match = re.search(r"/content/id/(\d+)", parsed.path)
        if not match or parsed.hostname != "www.binaced.es":
            continue
        title = _clean(anchor.get_text(" ", strip=True))
        if not title:
            continue
        container = anchor
        for _ in range(5):
            if container.parent is None:
                break
            container = container.parent
            text = _clean(container.get_text(" ", strip=True))
            if len(text) > len(title) + 10:
                break
        blob = _clean(container.get_text(" ", strip=True))
        category_node = container.select_one(".categories")
        category = _clean(category_node.get_text(" ", strip=True)) if category_node else None
        rec: dict[str, Any] = {
            "id": _identity("municipal-web", match.group(1)),
            "fuente": "ayuntamiento_web",
            "fuente_tablero": "ayuntamiento_web",
            "documento_id": match.group(1),
            "url": href,
            "url_fuente": base_url,
            "titulo": title,
            "descripcion": blob.replace(title, "", 1).strip() or None,
            "fecha_publicacion": _documented_date(blob),
        }
        if category:
            rec["categoria"] = category
        rows.setdefault(rec["id"], rec)
    next_url = None
    for anchor in soup.select("a[href]"):
        label = _clean(anchor.get_text(" ", strip=True)).casefold()
        if label in {"siguiente", "next"} and anchor.get("href") not in {None, "", "#", "javascript:;"}:
            next_url = urljoin(base_url, anchor["href"])
            break
    return list(rows.values()), next_url


def parse_sedipualba_rss(feed: str) -> list[dict[str, Any]]:
    root = ElementTree.fromstring(feed)
    found = {}
    for item in root.findall(".//item"):
        title = _clean(item.findtext("title", ""))
        href = _clean(item.findtext("link", ""))
        match = re.search(r"[?&]id=(\d+)", href)
        if not title or not match or urlparse(href).hostname != "binaced.sedipualba.es":
            continue
        rec = {
            "id": _identity("sedipualba", match.group(1)),
            "fuente": "sedipualba",
            "fuente_tablero": "sedipualba",
            "documento_id": match.group(1),
            "url": href,
            "url_fuente": SEDIPUALBA_RSS,
            "titulo": title,
        }
        pub_date = item.findtext("pubDate")
        if pub_date:
            from email.utils import parsedate_to_datetime
            try:
                rec["fecha_publicacion"] = parsedate_to_datetime(pub_date).date().isoformat()
            except (TypeError, ValueError, OverflowError):
                pass
        found[rec["id"]] = rec
    return list(found.values())


def walk_municipal_pages(start_url: str, fetch, max_pages: int = 200) -> tuple[list[dict[str, Any]], list[str], bool]:
    """Follow the board's explicit next links; stop and flag loops/caps/failures."""
    current: str | None = start_url
    visited: list[str] = []
    found: dict[str, dict[str, Any]] = {}
    truncated = False
    while current and current not in visited and len(visited) < max_pages:
        visited.append(current)
        try:
            entries, next_url = parse_municipal_listing(fetch(current), current)
            if not entries:
                raise ValueError("municipal notice listing has no extractable entries")
            for entry in entries:
                found.setdefault(entry["id"], entry)
            current = next_url
        except Exception:
            truncated = True
            current = None
            break
    if current and current in visited or current and len(visited) >= max_pages:
        truncated = True
    return list(found.values()), visited, truncated


def parse_notice_detail(page: str, url: str, source: str) -> dict[str, Any]:
    """Enrich a notice from its own public page without inferring absent fields."""
    soup = BeautifulSoup(page, "html.parser")
    text = _clean(soup.get_text(" ", strip=True))
    result: dict[str, Any] = {"url": url}
    heading = soup.select_one(".journal-content-article h1, .journal-content-article h2, .journal-content-article .asset-title, article h1, article h2, .titulo")
    title = _clean(heading.get_text(" ", strip=True)) if heading else ""
    if title and title.casefold() not in {"tablón de anuncios", "binaced ayuntamiento de"}:
        result["titulo"] = title
    if source == "sedipualba":
        match = re.search(r"Expuesto anteriormente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})\s+al\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
        if match:
            result["fecha_publicacion"] = _iso(match.group(1))
            result["fecha_fin"] = _iso(match.group(2))
        code = re.search(r"Código de anuncio:\s*(\w+)", text, re.I)
        if code:
            result["expediente"] = code.group(1)
    description_parts = []
    for node in soup.select(".descripcion, .contenido, .asset-content, article p"):
        value = _clean(node.get_text(" ", strip=True))
        if value and value not in description_parts:
            description_parts.append(value)
    if description_parts:
        result["descripcion"] = "\n".join(description_parts)
    links = []
    for anchor in soup.select("a[href]"):
        href = urljoin(url, anchor["href"])
        if urlparse(href).scheme in {"http", "https"} and href != url and ("document" in href.lower() or re.search(r"\.(pdf|docx?|xlsx?|odt)(?:$|\?)", href, re.I)):
            links.append({"titulo": _clean(anchor.get_text(" ", strip=True)) or None, "url": href})
    if links:
        result["adjuntos"] = list({link["url"]: link for link in links}.values())
    return result


class BinacedAyuntamientoAdapter(AyuntamientoAdapter):
    """Unión de tableros municipales públicos; never filters by subject/date."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.binaced.es")
        self.timeout = float(self.config.get("timeout", 35))

    def _get(self, session: requests.Session, url: str) -> str:
        response = session.get(url, timeout=self.timeout)
        response.raise_for_status()
        return response.content.decode(response.encoding or "utf-8", errors="replace")

    @staticmethod
    def _detail(session: requests.Session, rec: dict[str, Any], timeout: float) -> dict[str, Any]:
        response = session.get(rec["url"], timeout=timeout)
        response.raise_for_status()
        detail = parse_notice_detail(response.content.decode(response.encoding or "utf-8", errors="replace"), rec["url"], rec["fuente"])
        # A source listing date is authoritative when a detail page doesn't expose one.
        return {**rec, **{key: value for key, value in detail.items() if value is not None}}

    @staticmethod
    def _postback(session: requests.Session, url: str, page: str, control: str, value: str, timeout: float) -> str:
        soup = BeautifulSoup(page, "html.parser")
        form = soup.select_one("form")
        if form is None:
            raise ValueError("Sedipualba archive form missing")
        data: dict[str, str] = {}
        for item in form.select("input[name]"):
            if item.get("type", "").lower() in {"submit", "button", "image"}:
                continue
            data[item["name"]] = item.get("value", "")
        for select in form.select("select[name]"):
            selected = select.select_one("option[selected]") or select.select_one("option")
            data[select["name"]] = selected.get("value", "") if selected else ""
        data[control] = value
        data["__EVENTTARGET"] = control
        data["__EVENTARGUMENT"] = ""
        response = session.post(url, data=data, timeout=timeout)
        response.raise_for_status()
        return response.content.decode(response.encoding or "utf-8", errors="replace")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        rows: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        truncated = False
        clicks = 0

        # Current notices. Listing is the whole active page; RSS is an official
        # complementary index and can expose a notice missing from HTML.
        for url in (board_url, SEDIPUALBA_RSS):
            try:
                page = self._get(session, url)
                if url.endswith(".aspx") and "rss" in url:
                    for rec in parse_sedipualba_rss(page):
                        rows.setdefault(rec["id"], rec)
                else:
                    for rec in parse_sedipualba_listing(page, url):
                        prior = rows.get(rec["id"], {})
                        if prior.get("titulo", "").casefold() == "haga clic aquí para ver el anuncio" or not prior.get("titulo"):
                            rows[rec["id"]] = {**prior, **rec}
                        else:
                            rows[rec["id"]] = {**rec, **prior}
            except Exception:
                truncated = True

        # Retired notices are an explicit public archive. Read every year and
        # page advertised by the archive controls; flag an untraversable page.
        try:
            archive_page = self._get(session, SEDIPUALBA_ARCHIVE)
            archive_soup = BeautifulSoup(archive_page, "html.parser")
            year_select = archive_soup.select_one('select[name="ctl00$ctl00$cphM$cph$ddlAño"]')
            page_control = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
            years = [opt.get("value", "") for opt in year_select.select("option") if opt.get("value")] if year_select else []
            if year_select:
                for year in years:
                    try:
                        year_page = self._postback(session, SEDIPUALBA_ARCHIVE, archive_page, year_select["name"], year, self.timeout)
                        # The year selector only changes its value; the official
                        # search button applies it and refreshes the archive rows.
                        year_page = self._postback(
                            session, SEDIPUALBA_ARCHIVE, year_page,
                            "ctl00$ctl00$cphM$cph$btnBuscar", "", self.timeout,
                        )
                        variants = [(f"{SEDIPUALBA_ARCHIVE}&year={year}", year_page)]
                        clicks += 2
                        search_soup = BeautifulSoup(year_page, "html.parser")
                        search_pages = search_soup.select_one(f'select[name="{page_control}"]')
                        options = [opt.get("value", "") for opt in search_pages.select("option")] if search_pages else []
                        for rec in parse_sedipualba_listing(year_page, variants[0][0]):
                            rows.setdefault(rec["id"], rec)
                        before = {rec["id"] for rec in parse_sedipualba_listing(year_page, variants[0][0])}
                        for option in options[1:]:
                            next_page = self._postback(session, SEDIPUALBA_ARCHIVE, year_page, page_control, option, self.timeout)
                            after_rows = parse_sedipualba_listing(next_page, variants[0][0])
                            after = {rec["id"] for rec in after_rows}
                            clicks += 1
                            if not after or after == before:
                                truncated = True
                                break
                            for rec in after_rows:
                                rows.setdefault(rec["id"], rec)
                            before = after
                        if not before and options:
                            # An explicit empty search is a valid result, while an
                            # advertised pager with no rows is a failed page.
                            empty_text = _clean(search_soup.get_text(" ", strip=True)).casefold()
                            if len(options) > 1 and not any(token in empty_text for token in ("no se han encontrado", "sin resultados", "no hay anuncios")):
                                truncated = True
                    except Exception:
                        truncated = True
            else:
                # Fallback for an archive page with no year selector: read the
                # advertised page options using the official WebForms control.
                page_select = archive_soup.select_one(f'select[name="{page_control}"]')
                options = [opt.get("value", "") for opt in page_select.select("option")] if page_select else []
                for rec in parse_sedipualba_listing(archive_page, SEDIPUALBA_ARCHIVE):
                    rows.setdefault(rec["id"], rec)
                for option in options[1:]:
                    next_page = self._postback(session, SEDIPUALBA_ARCHIVE, archive_page, page_control, option, self.timeout)
                    for rec in parse_sedipualba_listing(next_page, SEDIPUALBA_ARCHIVE):
                        rows.setdefault(rec["id"], rec)
                    clicks += 1
        except Exception:
            truncated = True

        # Municipal website archive has its own pages and persistent content IDs.
        municipal_rows, municipal_pages, municipal_truncated = walk_municipal_pages(
            MUNICIPAL_BOARD, lambda page_url: self._get(session, page_url)
        )
        visited.update(municipal_pages)
        clicks += len(municipal_pages)
        truncated |= municipal_truncated
        for rec in municipal_rows:
            rows.setdefault(rec["id"], rec)

        # Detail pages contribute source metadata and attachments when present.
        enriched: list[dict[str, Any]] = []
        for rec in rows.values():
            try:
                enriched.append(self._detail(session, rec, self.timeout))
                clicks += 1
            except Exception:
                truncated = True
                enriched.append(rec)
        return BoardResult(board_url=board_url, anuncios=enriched, clicks=clicks, truncated=truncated)

    # The municipality has no accessible, verifiable planning inventory or
    # granted-licence register. These methods keep the adapter contract explicit.
    def backfill_proyectos(self, out_jsonl):
        raise RuntimeError("No reliable public planning feed verified for Binaced")

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        from pathlib import Path
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
