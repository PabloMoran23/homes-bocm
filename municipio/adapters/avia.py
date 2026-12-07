"""Public Avià notice board and linked municipal planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://avia.eadministracio.cat/board"
AVISOS_RSS_URL = "https://www.avia.cat/rss/13"
PLANNING_ROOT = "https://www.avia.cat/ajuntament/planejament-urbanistic"
PLANNING_INDEXES = (
    f"{PLANNING_ROOT}/poum",
    f"{PLANNING_ROOT}/modificacions-del-poum",
    f"{PLANNING_ROOT}/modificacions-del-poum/modificacions-en-tramit-daprovacio",
)
_PLANNING_PATH = urlparse(PLANNING_ROOT).path.rstrip("/")
_DMY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_CATALAN_DATE = re.compile(r"data\s+(?:de\s+)?(\d{1,2})\s+de\s+([a-zà-ú]+)\s+de\s+(\d{4})", re.I)
_MONTHS = dict(zip("gener febrer març abril maig juny juliol agost setembre octubre novembre desembre".split(), range(1, 13)))
_EMPTY = re.compile(r"no hi ha anuncis|no s'han trobat anuncis|no s’han trobat anuncis|cap anunci", re.I)


def _clean(value: str) -> str:
    return " ".join(value.split())


def _iso_dmy(value: str | None) -> str | None:
    match = _DMY.search(value or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _same_host(url: str, expected: str) -> bool:
    return urlparse(url).scheme in {"http", "https"} and urlparse(url).netloc.lower() == expected.lower()


def _next_page(soup: BeautifulSoup, page_url: str) -> str | None:
    """Return only an explicitly exposed next-page link, never synthesize pages."""
    host = urlparse(page_url).netloc
    for anchor in soup.select("a[href]"):
        label = " ".join((anchor.get_text(" ", strip=True), anchor.get("aria-label", ""), anchor.get("title", ""))).casefold()
        classes = " ".join(anchor.get("class", [])).casefold()
        rel = " ".join(anchor.get("rel", [])).casefold()
        if "next" not in rel and "next" not in classes and not any(x in label for x in ("següent", "seguent", "siguiente", "next page", "pàgina següent", "pagina seguent")):
            continue
        candidate = urljoin(page_url, anchor["href"])
        if _same_host(candidate, host):
            return candidate
    return None


def parse_board_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None, bool]:
    """Parse one official board page and its explicitly offered next page."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.AdvertisementBoardListPanel")
    if table is None:
        raise ValueError(f"La respuesta no contiene el tauler oficial: {page_url}")
    rows: list[dict[str, Any]] = []
    for tr in table.select("tbody tr"):
        cells = {" ".join(td.get("class", [])): _clean(td.get_text(" ", strip=True)) for td in tr.select("td[class]")}
        link = tr.select_one("td.class_name a[href]")
        if not link:
            continue
        visible_title = _clean(link.get_text(" ", strip=True))
        title = _clean(link.get("title", "")) or visible_title
        if not title:
            continue
        source_url = urljoin(page_url, link["href"])
        doc_id = urlparse(source_url).path.rstrip("/").rsplit("/", 1)[-1]
        identity = doc_id or hashlib.sha256("|".join((cells.get("class_folderCode", ""), title, cells.get("class_dateFrom", ""))).encode()).hexdigest()
        row: dict[str, Any] = {
            "id": "avia-eadministracio-" + identity.lower(),
            "fuente": "avia_eadministracio",
            "sede": urlparse(source_url).netloc,
            "documento_id": doc_id or None,
            "url": source_url,
            "titulo": title,
            "categoria": cells.get("class_boardCategory") or None,
            "procedimiento": cells.get("class_folderName") or None,
            "expediente": cells.get("class_folderCode") or None,
            "descripcion": cells.get("class_description") or None,
            "fecha_publicacion": _iso_dmy(cells.get("class_dateFrom")),
            "adjuntos": [source_url],
        }
        rows.append(row)
    explicitly_empty = bool(_EMPTY.search(soup.get_text(" ", strip=True)))
    return rows, _next_page(soup, page_url), explicitly_empty


def read_public_board(
    board_url: str = BOARD_URL,
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = 100,
    include_avisos: bool = True,
) -> BoardResult:
    """Read all pages exposed by the municipal board, deduplicating by stable id."""
    session = requests.Session()
    headers = {"User-Agent": "homes-municipio-avia/1.0"}

    def get(url: str) -> str:
        if fetch:
            return fetch(url)
        response = session.get(url, headers=headers, timeout=40)
        response.raise_for_status()
        if not _same_host(response.url, urlparse(url).netloc):
            raise ValueError(f"Redirección fuera del dominio oficial: {response.url}")
        return response.text

    by_id: dict[str, dict[str, Any]] = {}
    if fetch is None:
        # Avià's esPublico Gestiona page has the shared reader's fields and Wicket
        # behavior but omits the row CSS class its default selector expects. Keep
        # the shared reader's session, pagination loop, IDs and row extraction;
        # widen only its row selector for this documented markup variant.
        from municipio import gestiona_board

        original_row_pattern = gestiona_board._ROW
        original_parse_rows = gestiona_board.parse_rows

        def parse_gestiona_rows(markup: str, current_url: str) -> list[dict[str, Any]]:
            rows = original_parse_rows(markup, current_url)
            soup = BeautifulSoup(markup, "html.parser")
            source_titles: dict[str, str] = {}
            for anchor in soup.select("table.AdvertisementBoardListPanel td.class_name a[href]"):
                document_id = urlparse(urljoin(current_url, anchor["href"])).path.rstrip("/").rsplit("/", 1)[-1].lower()
                title = _clean(anchor.get("title", ""))
                if document_id and title:
                    source_titles[document_id] = title
            for row in rows:
                if row.get("documento_id") in source_titles:
                    row["titulo"] = source_titles[row["documento_id"]]
            return rows

        gestiona_board._ROW = re.compile(r"<tr[^>]*>.*?</tr>", re.I | re.S)
        gestiona_board.parse_rows = parse_gestiona_rows
        try:
            shared = gestiona_board.read_board(board_url, delay_s=0.4)
        finally:
            gestiona_board._ROW = original_row_pattern
            gestiona_board.parse_rows = original_parse_rows
        for row in shared.anuncios:
            by_id.setdefault(row["id"], row)
        pages = shared.clicks + 1
        truncated = shared.truncated
    else:
        url = board_url
        seen_pages: set[str] = set()
        pages = 0
        truncated = False
        while url:
            if url in seen_pages:
                truncated = True
                break
            if pages >= max_pages:
                truncated = True
                break
            seen_pages.add(url)
            try:
                page = get(url)
            except Exception:
                if pages == 0:
                    raise
                truncated = True
                break
            pages += 1
            rows, next_url, explicitly_empty = parse_board_page(page, url)
            if not rows and not explicitly_empty:
                raise ValueError(f"El tauler no confirma lista vacía ni expone anuncios: {url}")
            for row in rows:
                by_id.setdefault(row["id"], row)
            url = next_url
    if include_avisos:
        try:
            rss = get(AVISOS_RSS_URL)
            root = ElementTree.fromstring(rss)
            items = root.findall("./channel/item")
            if root.tag != "rss" or not root.findall("./channel"):
                raise ValueError("El feed RSS municipal no tiene estructura RSS reconocible")
            for item in items:
                item_url = _clean(item.findtext("link", ""))
                title = _clean(item.findtext("title", ""))
                if not item_url or not title or not _same_host(item_url, "www.avia.cat"):
                    continue
                stable = "avia-avisos-" + hashlib.sha256(item_url.encode()).hexdigest()[:20]
                raw_description = item.findtext("description", "")
                body = BeautifulSoup(raw_description, "html.parser")
                attachments = [urljoin(item_url, a["href"]) for a in body.select("a[href]")]
                for enclosure in item.findall("enclosure"):
                    if enclosure.get("url"):
                        attachments.append(urljoin(item_url, enclosure.get("url", "")))
                description = _clean(body.get_text(" ", strip=True)) or None
                try:
                    detail = BeautifulSoup(get(item_url), "html.parser")
                    article = detail.select_one(".article")
                    if article:
                        description = _clean(article.get_text(" ", strip=True)) or description
                        attachments.extend(
                            urljoin(item_url, a["href"])
                            for a in article.select("a[href]")
                            if urlparse(urljoin(item_url, a["href"])).path.casefold().endswith((".pdf", ".doc", ".docx"))
                        )
                except Exception:
                    truncated = True
                pub_date = item.findtext("pubDate")
                try:
                    publication = parsedate_to_datetime(pub_date).date().isoformat() if pub_date else None
                except (TypeError, ValueError, OverflowError):
                    publication = None
                by_id.setdefault(stable, {
                    "id": stable, "fuente": "avia_avisos_rss", "sede": "www.avia.cat",
                    "documento_id": None, "url": item_url, "titulo": title,
                    "categoria": "Avisos", "procedimiento": None, "expediente": None,
                    "descripcion": description,
                    "fecha_publicacion": publication, "adjuntos": list(dict.fromkeys(attachments)),
                    "origen_fuente": AVISOS_RSS_URL,
                })
        except Exception:
            # Keep the municipal board records and signal incomplete union coverage.
            truncated = True
    return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, pages - 1), truncated=truncated)


def parse_planning_inventory(pages: dict[str, str]) -> list[dict[str, Any]]:
    """Extract named municipal POUM instruments linked from official indexes."""
    records: dict[str, dict[str, Any]] = {}
    for index_url, markup in pages.items():
        soup = BeautifulSoup(markup, "html.parser")
        for anchor in soup.select("a[href]"):
            title = _clean(anchor.get_text(" ", strip=True))
            target = urljoin(index_url, anchor["href"])
            parsed = urlparse(target)
            if parsed.netloc.lower() != "www.avia.cat" or not parsed.path.startswith(_PLANNING_PATH + "/"):
                continue
            if parsed.path.rstrip("/") in {urlparse(x).path for x in PLANNING_INDEXES} or not title:
                continue
            # The municipal index groups individual modification pages below this
            # path; some article titles do not repeat the word POUM or end in .html.
            detail_page = parsed.path.startswith(_PLANNING_PATH + "/modificacions-del-poum/")
            if not (parsed.path.casefold().endswith(".html") or detail_page):
                continue
            key = "avia-plan-" + hashlib.sha256(target.encode()).hexdigest()[:16]
            records.setdefault(key, {
                "id": key, "municipio": "Avià", "codigo_ine": "08011", "titulo": title,
                "tipo": "modificació o instrument de planejament urbanístic", "url": target,
                "inventory_url": index_url, "source": "ayuntamiento", "origen": "inventario_planeamiento",
                "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
                "descripcion": None, "url_documento": target, "lat": None, "lon": None,
                "geometry": None, "publication_ready": False,
                "geometry_status": "No se ha verificado geometría pública asociada al expediente.",
            })
    return list(records.values())


class AviaAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        pages: dict[str, str] = {}
        for url in PLANNING_INDEXES:
            response = requests.get(url, timeout=40, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-avia/1.0")})
            response.raise_for_status()
            if urlparse(response.url).netloc.lower() != "www.avia.cat":
                raise ValueError(f"Redirección inesperada en inventario de planeamiento: {response.url}")
            pages[url] = response.text
        rows = parse_planning_inventory(pages)
        if not rows:
            raise ValueError("El inventario municipal dejó de exponer instrumentos de planeamiento identificables")
        for row in rows:
            response = requests.get(row["url"], timeout=40, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-avia/1.0")})
            response.raise_for_status()
            if urlparse(response.url).netloc.lower() != "www.avia.cat":
                raise ValueError(f"Redirección inesperada en detalle de planeamiento: {response.url}")
            detail = BeautifulSoup(response.text, "html.parser")
            article = detail.select_one(".article")
            text = _clean(article.get_text(" ", strip=True)) if article else _clean(detail.get_text(" ", strip=True))
            row["descripcion"] = text or None
            date_match = _CATALAN_DATE.search(text)
            if date_match:
                month = _MONTHS.get(date_match[2].casefold())
                if month:
                    try:
                        row["fecha_aprob"] = date(int(date_match[3]), month, int(date_match[1])).isoformat()
                    except ValueError:
                        pass
            attachments = [urljoin(response.url, a["href"]) for a in detail.select(".documents a[href]") if urlparse(urljoin(response.url, a["href"])).path.casefold().endswith((".pdf", ".doc", ".docx"))]
            if attachments:
                row["adjuntos"] = list(dict.fromkeys(attachments))
                row["url_documento"] = row["adjuntos"][0]
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_INDEXES, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_public_board(board_url)
