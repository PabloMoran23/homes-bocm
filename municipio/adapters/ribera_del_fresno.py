"""Public municipal notices and planning inventory for Ribera del Fresno."""
from __future__ import annotations

import json
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://riberadelfresno.es/tablon.php?ini=0"
PLANNING_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
ARCHIVE_HOST = "riberadelfresno.es"
PLANNING_HOST = "sitex.juntaex.es"
USER_AGENT = "homes-municipio-ribera-del-fresno/1.0"
DATE_RE = re.compile(r"^(\d{2})-(\d{2})-(\d{4})$")
MAX_ARCHIVE_PAGES = 100


def _iso_dmy(value: str) -> str | None:
    match = DATE_RE.fullmatch(value.strip())
    if not match:
        return None
    try:
        return datetime(int(match[3]), int(match[2]), int(match[1])).date().isoformat()
    except ValueError:
        return None


def _safe_get(fetch: Callable[[str], str], url: str, host: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != host:
        raise ValueError(f"Unexpected source URL: {url}")
    return fetch(url)


def parse_archive_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse all archive entries and exposed numbered pages, without filtering."""
    soup = BeautifulSoup(page, "html.parser")
    if "Tablón de Anuncios" not in soup.get_text(" ", strip=True):
        raise ValueError(f"Not the municipal notice archive: {page_url}")
    entries: list[dict[str, Any]] = []
    for anchor in soup.select("ul.link-list a[href]"):
        href = anchor.get("href", "")
        if not re.fullmatch(r"ver\.php\?pag=[0-9]+", href):
            continue
        spans = anchor.find_all("span")
        date_text = spans[0].get_text(" ", strip=True) if spans else ""
        text_spans = [span.get_text(" ", strip=True) for span in spans]
        title = " ".join((next((value for value in reversed(text_spans[1:]) if value),
                              anchor.get_text(" ", strip=True))).split())
        # The title span also contains a decorative external-link icon, which has no text.
        title = re.sub(r"\s+", " ", title).strip()
        document_id = parse_qs(urlparse(href).query).get("pag", [""])[0]
        detail_url = urljoin(page_url, href)
        if not title or not document_id:
            continue
        entries.append({
            "id": f"ribera-del-fresno-web-{document_id}",
            "fuente": "web_municipal_archivo",
            "fuente_id": document_id,
            "sede": ARCHIVE_HOST,
            "url": detail_url,
            "url_listado": page_url,
            "titulo": title,
            "fecha_publicacion": _iso_dmy(date_text),
            "categoria": None,
            "procedimiento": None,
        })
    page_urls: list[str] = []
    for anchor in soup.select("a[href]"):
        label = anchor.get_text(" ", strip=True)
        href = anchor.get("href", "")
        parsed = urlparse(href)
        if (re.fullmatch(r"\d+", label) and parsed.path.endswith("/tablon.php")
                or re.fullmatch(r"\d+", label) and parsed.path == "tablon.php"):
            target = urljoin(page_url, href)
            q = parse_qs(urlparse(target).query)
            if q.get("ini") and target not in page_urls:
                page_urls.append(target)
    return entries, page_urls


def _detail_metadata(page: str, record: dict[str, Any], detail_url: str) -> None:
    soup = BeautifulSoup(page, "html.parser")
    attachments: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(detail_url, anchor.get("href", ""))
        parsed = urlparse(href)
        if parsed.hostname not in {ARCHIVE_HOST, "www." + ARCHIVE_HOST}:
            continue
        path = parsed.path.lower()
        if ("/documentos/" in path or "/descarga" in path or
                path.endswith((".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".jpg", ".png"))):
            attachments.setdefault(href, {"titulo": anchor.get_text(" ", strip=True), "url": href})
    if attachments:
        record["adjuntos"] = list(attachments.values())
    text = " ".join(soup.get_text(" ", strip=True).split())
    if text:
        record["descripcion"] = text[:6000]


def read_municipal_archive(
    archive_url: str = ARCHIVE_URL,
    *,
    fetch: Callable[[str], str] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    delay_s: float = 0.1,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> BoardResult:
    if fetch is None:
        def fetch(url: str) -> str:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=30) as response:
                if len(response.geturl()) > 2048:
                    raise ValueError("Unexpected redirect URL")
                return response.read(4_000_001).decode(response.headers.get_content_charset() or "utf-8")

    queue = [archive_url]
    seen_pages: set[str] = set()
    entries: dict[str, dict[str, Any]] = {}
    truncated = False
    clicks = 0
    while queue and len(seen_pages) < max_pages:
        current = queue.pop(0)
        if current in seen_pages:
            continue
        seen_pages.add(current)
        try:
            page = _safe_get(fetch, current, ARCHIVE_HOST)
            rows, pages = parse_archive_page(page, current)
        except Exception:
            truncated = True
            break
        for row in rows:
            entries.setdefault(row["id"], row)
        for target in pages:
            if target not in seen_pages and target not in queue:
                queue.append(target)
        clicks += 1
        if queue:
            sleep(delay_s)
    if queue:
        truncated = True
    # The archive item pages expose source descriptions and attachments.
    for record in entries.values():
        try:
            _detail_metadata(_safe_get(fetch, record["url"], ARCHIVE_HOST), record, record["url"])
        except Exception:
            truncated = True
    return BoardResult(board_url=archive_url, anuncios=list(entries.values()), clicks=clicks, truncated=truncated)


def parse_planning_inventory(page: str, inventory_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for row in soup.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.select("th,td")]
        if len(cells) < 4 or cells[3].casefold() != "ribera del fresno":
            continue
        link = row.select_one('a[href*="ptofigura="]')
        if not link:
            continue
        reference, raw_date, registry_code, _ = cells[:4]
        planning_url = urljoin(inventory_url, link["href"])
        if urlparse(planning_url).hostname != PLANNING_HOST:
            continue
        figure_id = parse_qs(urlparse(planning_url).query).get("ptofigura", [""])[0]
        if not figure_id.isdigit():
            continue
        registry_date = None
        match = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", raw_date)
        if match:
            registry_date = f"{match[3]}-{match[2]}-{match[1]}"
        key = f"ribera-del-fresno-sitex-{figure_id}"
        records.setdefault(key, {
            "id": key, "municipio": "Ribera del Fresno", "codigo_ine": "06113",
            "titulo": f"Instrumento de planeamiento {registry_code} ({reference})",
            "tipo": "instrumento de planeamiento urbanístico", "estado": cells[4] if len(cells) > 4 else None,
            "fecha_registro": registry_date,
            "url": planning_url, "url_listado": inventory_url,
            "source": "ayuntamiento", "origen": "registro_sitex_extremadura",
            "publication_ready": False, "geometry_status": "No se expone geometría en el registro consultado",
        })
    if not records:
        raise ValueError("SITEX no devolvió filas verificables de Ribera del Fresno")
    return list(records.values())


def enrich_planning_record(page: str, record: dict[str, Any], detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    fields: dict[str, str] = {}
    for row in soup.select("table.juntaex tr"):
        heading = row.find("th")
        cell = row.find("td")
        if heading and cell:
            fields[" ".join(heading.get_text(" ", strip=True).split())] = " ".join(cell.get_text(" ", strip=True).split())
    name = fields.get("Figura urbanística")
    if name:
        record["titulo"] = name
        record["descripcion"] = name
    if fields.get("Estado"):
        record["estado"] = fields["Estado"]
    for source, target in (("Fecha AD", "fecha_aprob"), ("Fecha de depósito", "fecha_deposito"),
                           ("Fecha de publicación AD", "fecha_publicacion")):
        value = fields.get(source)
        if value:
            record[target] = _iso_dmy(value.replace("/", "-"))
    record["url_ficha"] = detail_url
    attachments: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        target = urljoin(detail_url, anchor.get("href", ""))
        parsed = urlparse(target)
        if parsed.scheme == "https" and parsed.hostname == PLANNING_HOST and re.search(r"\.(?:pdf|docx?|odt|xlsx?)(?:$|\?)", parsed.path, re.I):
            attachments.setdefault(target, {"titulo": anchor.get_text(" ", strip=True), "url": target})
    if attachments:
        record["documentos"] = list(attachments.values())
    return record


class RiberaDelFresnoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://riberadelfresno.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Keep the shared Gestiona reader for the live board, plus the official
        # municipal website archive hosted by Diputación de Badajoz.
        active = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        archive = read_municipal_archive(
            self.config.get("archive_url", ARCHIVE_URL),
            delay_s=float(self.config.get("request_delay_s", 0.1)),
        )
        records: dict[str, dict[str, Any]] = {}
        for record in active.anuncios + archive.anuncios:
            records.setdefault(str(record.get("id") or record.get("url")), record)
        return BoardResult(board_url=board_url, anuncios=list(records.values()),
                           clicks=active.clicks + archive.clicks,
                           truncated=active.truncated or archive.truncated)

    @staticmethod
    def _fetch(url: str) -> str:
        req = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(req, timeout=30) as response:
            return response.read(4_000_001).decode(response.headers.get_content_charset() or "utf-8")

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        page = self._fetch(self.config.get("planning_url", PLANNING_URL))
        rows = parse_planning_inventory(page, self.config.get("planning_url", PLANNING_URL))
        for row in rows:
            figure_id = parse_qs(urlparse(row["url"]).query)["ptofigura"][0]
            detail_url = f"https://{PLANNING_HOST}/SITEX/ptofiguras/viewsigcat/{figure_id}"
            enrich_planning_record(self._fetch(detail_url), row, detail_url)
        return {**self._write(out_jsonl, rows), "source": self.config.get("planning_url", PLANNING_URL),
                "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
