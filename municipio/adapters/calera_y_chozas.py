"""Official planning document inventory for Calera y Chozas."""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


PLANNING_URL = "https://caleraychozas.com/urbanismo-calera-y-chozas-normas-subsidiarias.htm"
OFFICIAL_HOST = "caleraychozas.com"
USER_AGENT = "homes-municipio-calera-y-chozas/1.0"
AVISOS_URL = "https://caleraychozas.com/actualidad/avisos-calera-y-chozas/"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DATE = re.compile(r"\b(\d{1,2})\s+([A-Za-záéíóúñ]+)\s+(\d{4})\b", re.I)
_ATTACHMENT = re.compile(r"\.(?:pdf|docx?|xlsx?|odt|ods|zip|rar|jpg|jpeg|png)$", re.I)


def _iso_spanish_date(value: str) -> str | None:
    match = _DATE.search(value)
    if not match:
        return None
    day, month_name, year = match.groups()
    month = MONTHS.get(month_name.lower())
    if month is None:
        return None
    try:
        from datetime import date
        return date(int(year), month, int(day)).isoformat()
    except ValueError:
        return None


def parse_avisos_page(page: str, page_url: str = AVISOS_URL) -> tuple[list[dict], str | None]:
    """Parse one official Avisos archive page and its explicit next-page link."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for article in soup.select("article.post_archive"):
        anchor = article.select_one("h3.entry-title a[href]")
        if not anchor:
            continue
        title = " ".join(anchor.get_text(" ", strip=True).split())
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname not in {OFFICIAL_HOST, "www." + OFFICIAL_HOST}:
            continue
        meta = article.select_one(".entry-date")
        date_text = " ".join(meta.get_text(" ", strip=True).split()) if meta else ""
        excerpt = article.select_one(".entry-content")
        categories = list(dict.fromkeys(
            " ".join(x.get_text(" ", strip=True).split())
            for x in article.select(".byline.category .cat-name")
            if x.get_text(" ", strip=True)
        ))
        identity = hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
        rows.append({
            "id": f"calera-y-chozas-avisos-{identity}",
            "source": "web_avisos",
            "sede": OFFICIAL_HOST,
            "url": url,
            "fuente_url": page_url,
            "titulo": title,
            "fecha_publicacion": _iso_spanish_date(date_text),
            "fecha_publicacion_texto": date_text or None,
            "categoria": " / ".join(categories) if categories else None,
            "descripcion": " ".join(excerpt.get_text(" ", strip=True).split()) if excerpt else None,
            "adjuntos": [],
        })
    next_page = None
    for anchor in soup.select("a[href]"):
        text = " ".join(anchor.get_text(" ", strip=True).split()).lower()
        if anchor.get("rel") == ["next"] or text in {"next", "siguiente", "entradas siguientes"}:
            candidate = urljoin(page_url, anchor["href"])
            if urlparse(candidate).hostname in {OFFICIAL_HOST, "www." + OFFICIAL_HOST}:
                next_page = candidate
            break
    return rows, next_page


def read_avisos_archive(
    *, base_url: str = AVISOS_URL, fetch=None, delay_s: float = 0.2,
    max_pages: int = 30, max_details: int = 500,
) -> tuple[list[dict], int, bool]:
    """Read all pages of the official municipal Avisos archive and linked post details."""
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    def get(url: str) -> tuple[str, str]:
        if fetch is not None:
            return fetch(url)
        response = session.get(url, timeout=45)
        response.raise_for_status()
        if urlparse(response.url).hostname not in {OFFICIAL_HOST, "www." + OFFICIAL_HOST}:
            raise ValueError(f"Unexpected municipal Avisos redirect: {response.url}")
        return response.url, response.text

    records: dict[str, dict] = {}
    visited: set[str] = set()
    url: str | None = base_url
    truncated = False
    while url and len(visited) < max_pages:
        if url in visited:
            truncated = True
            break
        visited.add(url)
        try:
            final_url, page = get(url)
        except Exception:  # noqa: BLE001 - preserve partial archive results
            truncated = True
            break
        parsed, next_url = parse_avisos_page(page, final_url)
        if not parsed:
            truncated = True
            break
        for row in parsed:
            records.setdefault(row["url"], row)
        url = next_url
        if url:
            time.sleep(delay_s)
    if url:
        truncated = True

    # Archive cards expose summaries. Follow the municipal post pages to retain
    # official attachments and mark inaccessible detail pages as partial coverage.
    for index, row in enumerate(records.values()):
        if index >= max_details:
            truncated = True
            break
        try:
            final_url, detail = get(row["url"])
            row["url"] = final_url
            soup = BeautifulSoup(detail, "html.parser")
            body = soup.select_one(".entry-content")
            if body:
                links = []
                for anchor in body.select("a[href]"):
                    target = urljoin(final_url, anchor["href"])
                    if _ATTACHMENT.search(urlparse(target).path):
                        links.append(target)
                row["adjuntos"] = list(dict.fromkeys(links))
                full_description = " ".join(body.get_text(" ", strip=True).split())
                if full_description:
                    row["descripcion"] = full_description
        except Exception:  # noqa: BLE001 - preserve the archive card
            truncated = True
        if delay_s and index + 1 < len(records):
            time.sleep(delay_s)
    return list(records.values()), max(0, len(visited) - 1), truncated


def _merge_notice_sources(board_rows: list[dict], archive_rows: list[dict]) -> list[dict]:
    """Union source rows, coalescing exact title/date mirrors."""
    merged: dict[tuple[str, str | None], dict] = {}
    for row in [*board_rows, *archive_rows]:
        title = " ".join(str(row.get("titulo") or "").casefold().split())
        key = (title, row.get("fecha_publicacion"))
        current = merged.get(key)
        if current is None:
            merged[key] = dict(row)
            continue
        sources = list(current.get("fuentes_adicionales") or [])
        sources.append({"source": row.get("source") or row.get("fuente"), "url": row.get("url")})
        current["fuentes_adicionales"] = sources
        if not current.get("adjuntos") and row.get("adjuntos"):
            current["adjuntos"] = row["adjuntos"]
        for field in ("descripcion", "categoria", "procedimiento", "expediente"):
            if not current.get(field) and row.get(field):
                current[field] = row[field]
    return list(merged.values())


def parse_planning_inventory(page: str, page_url: str = PLANNING_URL) -> list[dict]:
    """Return the linked official planning documents without inferring dates."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        title = " ".join(anchor.get_text(" ", strip=True).split())
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.hostname not in {OFFICIAL_HOST, "www." + OFFICIAL_HOST}:
            continue
        if not parsed.path.lower().endswith(".pdf") or not title:
            continue
        identity = hashlib.sha256(target.encode("utf-8")).hexdigest()[:20]
        record_id = f"calera-y-chozas-plan-{identity}"
        records.setdefault(record_id, {
            "id": record_id,
            "municipio": "Calera y Chozas",
            "codigo_ine": "45028",
            "titulo": title,
            "tipo": "documentación urbanística municipal",
            "url": target,
            "inventory_url": page_url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    return list(records.values())


class CaleraYChozasAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
        archive_rows, archive_clicks, archive_truncated = read_avisos_archive(
            base_url=str(self.config.get("avisos_url") or AVISOS_URL),
            delay_s=float(self.config.get("request_delay_s") or 0.2)
        )
        return BoardResult(
            board_url=board_url,
            anuncios=_merge_notice_sources(board.anuncios, archive_rows),
            clicks=board.clicks + archive_clicks,
            truncated=board.truncated or archive_truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        url = str(self.config.get("planning_url") or PLANNING_URL)
        response = requests.get(
            url, timeout=45,
            headers={"User-Agent": str(self.config.get("user_agent") or USER_AGENT)},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname not in {OFFICIAL_HOST, "www." + OFFICIAL_HOST}:
            raise ValueError(f"Unexpected planning inventory redirect: {response.url}")
        records = parse_planning_inventory(response.text, response.url)
        if not records:
            raise ValueError(f"No official planning documents found at {response.url}")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records),
            encoding="utf-8",
        )
        return {
            "count": len(records),
            "written": len(records),
            "publication_ready": False,
            "coverage": "official_planning_document_inventory",
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
