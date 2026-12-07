"""Public notice board and official PLAU planning archive for La Pedraja de Portillo."""
from __future__ import annotations

import hashlib
import json
import re
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?provincia=47&municipio=111&bInfoPublica=N"
PLANNING_BASE = "https://servicios.jcyl.es"
MAX_PLANNING_PAGES = 100
NEWS_URL = "https://lapedrajadeportillo.ayuntamientosdevalladolid.es/al-dia/noticias"
NEWS_HOST = "lapedrajadeportillo.ayuntamientosdevalladolid.es"
MAX_NEWS_PAGES = 100
MONTHS = {
    "ENERO": 1, "FEBRERO": 2, "MARZO": 3, "ABRIL": 4, "MAYO": 5, "JUNIO": 6,
    "JULIO": 7, "AGOSTO": 8, "SEPTIEMBRE": 9, "OCTUBRE": 10, "NOVIEMBRE": 11, "DICIEMBRE": 12,
}


def _iso_date(value: str | None) -> str | None:
    match = re.search(r"\b(\d{2})/(\d{2})/(\d{4})\b", value or "")
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_planning_page(page: str, page_url: str = PLANNING_URL) -> tuple[list[dict[str, Any]], int, int | None]:
    """Return page records, next offset (or current row count), and reported total."""
    soup = BeautifulSoup(page, "html.parser")
    table = next((t for t in soup.find_all("table") if t.select_one("td.textoTabla, td.textoTablaN")), None)
    if table is None:
        raise ValueError("PLAU planning result table missing")
    records: list[dict[str, Any]] = []
    for row in table.find_all("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 5:
            continue
        figure = cells[0].get_text(" ", strip=True)
        instrument = cells[1].get_text(" ", strip=True)
        pub_cell = cells[2]
        publication = pub_cell.get_text(" ", strip=True)
        agreement = cells[3].get_text(" ", strip=True)
        title_cell = cells[4]
        title = title_cell.get_text(" ", strip=True)
        if not title or not figure:
            continue
        doc_link = next((a for a in row.select("a[href]") if "cDocId=" in a.get("href", "")), None)
        official_link = next((a for a in pub_cell.select("a[href]") if "doGoBoletin" in a.get("onclick", "")), None)
        doc_url = urljoin(page_url, doc_link["href"]) if doc_link else None
        if doc_url:
            doc_url = re.sub(r";jsessionid=[^/?]+", "", doc_url)
        official_url = None
        if official_link:
            doc_id = re.search(r"doGoBoletin\(['\"]?(\d+)", official_link.get("onclick", ""))
            if doc_id:
                official_url = f"{PLANNING_BASE}/PlanPublica/openBoletinDoc.do?cDocId={doc_id.group(1)}"
        document_id_match = re.search(r"cDocId=(\d+)", doc_url or "")
        if not document_id_match and official_link:
            document_id_match = re.search(r"doGoBoletin\(['\"]?(\d+)", official_link.get("onclick", ""))
        identity = document_id_match.group(1) if document_id_match else hashlib.sha256(
            f"{figure}|{instrument}|{title}|{publication}|{agreement}".encode("utf-8")
        ).hexdigest()[:20]
        records.append({
            "id": f"plau-47111-{identity}",
            "municipio": "La Pedraja de Portillo",
            "codigo_ine": "47111",
            "titulo": title,
            "tipo": f"{figure}: {instrument}",
            "fecha_publicacion": _iso_date(publication),
            "fecha_acuerdo": _iso_date(agreement),
            "url": page_url,
            "url_documento": doc_url,
            "url_bocyl": official_url,
            "source": "junta_castilla_y_leon_plau",
            "origen": "archivo_planeamiento_municipal",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    total_match = re.search(r"Mostrando resultados\s*<strong>\d+\s*-\s*\d+</strong>\s*de\s*<strong>(\d+)</strong>", page, re.I)
    total = int(total_match.group(1)) if total_match else None
    shown_match = re.search(r"Mostrando resultados\s*<strong>(\d+)\s*-\s*(\d+)</strong>", page, re.I)
    offset = int(shown_match.group(1)) - 1 if shown_match else 0
    return records, offset, total


def _next_page_url(page: str, current_offset: int) -> str | None:
    # The page contains both sort links (offset 0) and actual pager links.
    # Follow the greatest forward offset; selecting the first JS link loops.
    candidates: list[tuple[int, str]] = []
    for match in re.finditer(r"doResults\('results',\s*unescape\('([^']+)", page):
        encoded = unescape(match.group(1)).replace("%26", "&")
        query = parse_qs(urlsplit(encoded).query)
        offset_values = query.get("pager.offset") or []
        if not offset_values:
            continue
        offset = int(offset_values[-1])
        if offset <= current_offset:
            continue
        query_string = urlencode({key: value[-1] for key, value in query.items()})
        path = urlsplit(encoded).path.rsplit("/", 1)[-1]
        candidates.append((offset, f"{PLANNING_BASE}/PlanPublica/{path}?{query_string}"))
    return max(candidates, default=(0, None), key=lambda candidate: candidate[0])[1]


def _article_date(text: str) -> str | None:
    match = re.search(r"\b(\d{1,2})\s+DE\s+(ENERO|FEBRERO|MARZO|ABRIL|MAYO|JUNIO|JULIO|AGOSTO|SEPTIEMBRE|OCTUBRE|NOVIEMBRE|DICIEMBRE),?\s+(\d{4})\b", text.upper())
    if not match:
        return None
    from datetime import date
    try:
        return date(int(match.group(3)), MONTHS[match.group(2)], int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_news_page(page: str, page_url: str = NEWS_URL) -> tuple[list[dict[str, Any]], str | None]:
    soup = BeautifulSoup(page, "html.parser")
    container = soup.select_one(".dipva-aytos-3-columnas-vertical")
    if container is None:
        raise ValueError("Municipal news list missing")
    rows = []
    for article in container.select(".journal-content-article[data-analytics-asset-id]"):
        title = (article.get("data-analytics-asset-title") or "").strip()
        article_id = (article.get("data-analytics-asset-id") or "").strip()
        link = article.select_one("a[href]")
        if not title or not article_id or link is None:
            continue
        article_url = urljoin(page_url, link["href"])
        if urlsplit(article_url).hostname != NEWS_HOST:
            continue
        rows.append({
            "id": f"liferay-la-pedraja-{article_id}",
            "source": "portal_municipal_al_dia",
            "url": article_url,
            "url_listado": page_url,
            "titulo": title,
            "categoria": "Noticias",
            "descripcion": " ".join(article.get_text(" ", strip=True).split()),
            "archivo_id": article_id,
        })
    next_page = None
    for link in soup.select("a[href]"):
        if link.get_text(" ", strip=True).lower() == "página 2":
            next_page = urljoin(page_url, link["href"])
            break
    # Actual continuation is selected below from the requested current page.
    return rows, next_page


def _news_next_page(page: str, page_url: str, page_number: int) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    target_label = f"página {page_number + 1}"
    for link in soup.select("a[href]"):
        if link.get_text(" ", strip=True).lower() == target_label:
            return urljoin(page_url, link["href"])
    return None


def _enrich_news_record(record: dict[str, Any], session: requests.Session) -> dict[str, Any]:
    response = session.get(record["url"], timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    article = next((node for node in soup.select(".journal-content-article[data-analytics-asset-id]")
                    if node.get("data-analytics-asset-id") == record["archivo_id"]), None)
    if article is None:
        raise ValueError("Municipal publication detail not found")
    text = " ".join(article.get_text(" ", strip=True).split())
    attachments = []
    for link in article.select("a[href]"):
        target = urljoin(response.url, link["href"])
        path = urlsplit(target).path.lower()
        if urlsplit(target).hostname == NEWS_HOST and ("/documents/" in path or path.endswith((".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx"))):
            attachments.append({"titulo": link.get_text(" ", strip=True) or record["titulo"], "url": target})
    record["descripcion"] = text
    record["fecha_publicacion"] = _article_date(text)
    record["adjuntos"] = attachments
    record["url"] = response.url
    return record


class LaPedrajaDePortilloAdapter(AyuntamientoAdapter):
    """The notices are read by the shared Gestiona reader configured in manifest."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://lapedrajadeportillo.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        merged: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
            merged.update((row["id"], row) for row in board.anuncios)
            clicks = board.clicks
            truncated = board.truncated
        except Exception:
            clicks = 0
            truncated = True

        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-la-pedraja-de-portillo/1.0"})
        url = NEWS_URL
        seen: set[str] = set()
        page_number = 1
        while pages < MAX_NEWS_PAGES:
            if url in seen:
                truncated = True
                break
            seen.add(url)
            try:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                if urlsplit(response.url).hostname != NEWS_HOST:
                    raise ValueError("Municipal news list redirected outside its official host")
                rows, _ = parse_news_page(response.text, response.url)
            except Exception:
                truncated = True
                break
            pages += 1
            for record in rows:
                try:
                    record = _enrich_news_record(record, session)
                except Exception as exc:
                    # Preserve the title and official detail URL from the list;
                    # expose the failed detail as incomplete coverage.
                    truncated = True
                    record.setdefault("fecha_publicacion", None)
                    record.setdefault("adjuntos", [])
                    status = getattr(getattr(exc, "response", None), "status_code", None)
                    record["detalle_error"] = f"HTTP {status}" if status else type(exc).__name__
                merged.setdefault(record["id"], record)
            next_url = _news_next_page(response.text, response.url, page_number)
            if not next_url:
                break
            url = next_url
            page_number += 1
        else:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(merged.values()), clicks=clicks + max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-la-pedraja-de-portillo/1.0"})
        url = str(self.config.get("planning_url") or PLANNING_URL).replace("%26", "&")
        by_id: dict[str, dict[str, Any]] = {}
        seen: set[str] = set()
        truncated = False
        for _ in range(MAX_PLANNING_PAGES):
            if url in seen:
                truncated = True
                break
            seen.add(url)
            response = session.get(url, timeout=30)
            response.raise_for_status()
            if not response.url.startswith(PLANNING_BASE + "/PlanPublica/"):
                raise ValueError("Unexpected redirect outside the official PLAU archive")
            rows, offset, total = parse_planning_page(response.text, response.url)
            for record in rows:
                by_id.setdefault(record["id"], record)
            next_url = _next_page_url(response.text, offset)
            if not next_url:
                if total is not None and len(by_id) < total:
                    truncated = True
                break
            url = next_url
        else:
            truncated = True
        result = self._write(out_jsonl, list(by_id.values()))
        result.update({"source": "junta_castilla_y_leon_plau", "pages": len(seen), "truncated": truncated})
        return result

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        result = self._write(out_jsonl, [])
        result.update({"disabled": True, "reason": "No verified public licence register"})
        return result

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
