"""Arenas de San Juan municipal adapter; notices use the shared Gestiona reader."""
from __future__ import annotations

import hashlib
import re
import time
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=058"
ARCHIVE_ROOT = "https://sedescr.dipucr.es/contenido/general/etablon/repositorio/058/"
MAX_ARCHIVE_PAGES = 100
INFOMANCHA_SECTIONS = {
    "Anuncios y Licitaciones": "https://arenasdesanjuan.infomancha.com/seccion-59/anuncios-y-licitaciones/",
    "Convocatorias de Empleo": "https://arenasdesanjuan.infomancha.com/seccion-199/convocatorias-de-empleo/",
    "Ordenanzas": "https://arenasdesanjuan.infomancha.com/seccion-47/ordenanzas/",
}


def _iso_date(raw: str) -> str | None:
    match = re.search(r"(\d{1,2})\s+([A-Za-zÁÉÍÓÚáéíóú]+)\s+(\d{4})", raw)
    if not match:
        return None
    months = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
        "ene": 1, "febrero": 2, "marzo": 3, "abr": 4, "mayo": 5,
        "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
        "octubre": 10, "noviembre": 11, "diciembre": 12,
    }
    month = months.get(match.group(2).lower()[:3]) or months.get(match.group(2).lower())
    if not month:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_archive_page(page: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table[id$='tabla_publicaciones']")
    if table is None:
        raise ValueError("Diputación eTablon archive results table is missing")
    records = []
    for row in table.select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 5:
            continue
        values = [cell.get_text(" ", strip=True) for cell in cells]
        title, description, service, category, validity = values[:5]
        document = re.search(r"'nombreArchivo':'([^']+\.pdf)'", str(row), re.I)
        if not title:
            continue
        filename = document.group(1) if document else None
        attachment = urljoin(ARCHIVE_ROOT, filename) if filename else None
        dates = re.findall(r"\d{1,2}\s+[A-Za-zÁÉÍÓÚáéíóú]+\s+\d{4}", validity)
        published = _iso_date(dates[0]) if dates else None
        expires = _iso_date(dates[1]) if len(dates) > 1 else None
        identity_source = filename or "|".join((title, description, service, category, validity))
        identity = hashlib.sha256(f"dipucr-etablon|{identity_source}".encode()).hexdigest()[:20]
        records.append({
            "id": f"dipucr-etablon-{identity}",
            "fuente": "dipucr_etablon",
            "fuente_original": "Tablón municipal eTablon de Diputación de Ciudad Real",
            "documento_id": filename.removesuffix(".pdf") if filename else None,
            "url": attachment or ARCHIVE_URL,
            "pagina_fuente": ARCHIVE_URL,
            "adjuntos": [{"titulo": filename, "url": attachment}] if attachment else [],
            "titulo": title,
            "descripcion": description or None,
            "servicio": service or None,
            "categoria": category or None,
            "procedimiento": None,
            "fecha_publicacion": published,
            "fecha_fin": expires,
            "celdas": {"vigencia_original": validity},
        })
    return records


def _form_payload(form) -> dict[str, str]:
    return {
        item.get("name"): item.get("value", "")
        for item in form.select("input[name]")
        if item.get("name")
    }


def parse_infomancha_page(page: str, page_url: str, category: str) -> tuple[list[dict[str, Any]], list[str]]:
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for link in soup.select("a[href]"):
        href = urljoin(page_url, link.get("href", ""))
        if "/userfiles/" not in href or not re.search(r"\.pdf(?:$|\?)", href, re.I):
            continue
        title = link.get_text(" ", strip=True)
        if not title:
            continue
        canonical = href.split("?", 1)[0]
        identity = hashlib.sha256(f"infomancha|{canonical}".encode()).hexdigest()[:20]
        records.setdefault(identity, {
            "id": f"infomancha-{identity}",
            "fuente": "infomancha_municipal",
            "fuente_original": "Portal municipal Infomancha",
            "documento_id": canonical.rsplit("/", 1)[-1],
            "url": canonical,
            "pagina_fuente": page_url,
            "titulo": title,
            "categoria": category,
            "procedimiento": None,
            "fecha_publicacion": None,
            "fecha_fin": None,
            "adjuntos": [{"titulo": title, "url": canonical}],
        })
    pages = []
    for link in soup.select("a[rel~=next], .pagination a[href], a.next[href]"):
        target = urljoin(page_url, link.get("href", ""))
        if target != page_url and target not in pages:
            pages.append(target)
    return list(records.values()), pages


def read_infomancha_sections(*, session=None, max_pages: int = 100, sleep=time.sleep):
    """Read official municipal announcement, employment, and ordinance lists."""
    session = session or requests.Session()
    records: dict[str, dict[str, Any]] = {}
    visited: set[str] = set()
    requests_made = 0
    truncated = False
    for category, start_url in INFOMANCHA_SECTIONS.items():
        pending = [start_url]
        while pending:
            url = pending.pop(0)
            if url in visited:
                continue
            if len(visited) >= max_pages:
                truncated = True
                pending.clear()
                break
            visited.add(url)
            try:
                response = session.get(url, timeout=30, headers={"User-Agent": "homes-municipio-arenas/1.0"})
                response.raise_for_status()
                items, next_pages = parse_infomancha_page(response.text, response.url, category)
            except Exception:  # noqa: BLE001 - return the accessible sources and mark gaps
                truncated = True
                continue
            for item in items:
                if item["id"] in records:
                    existing = records[item["id"]]
                    if category not in existing.setdefault("categorias_fuente", [existing["categoria"]]):
                        existing["categorias_fuente"].append(category)
                    if response.url not in existing.setdefault("paginas_fuente", [existing["pagina_fuente"]]):
                        existing["paginas_fuente"].append(response.url)
                else:
                    records[item["id"]] = item
            for target in next_pages:
                if target not in visited and target not in pending:
                    pending.append(target)
            requests_made += 1
            if pending:
                sleep(0.1)
    return list(records.values()), requests_made, truncated


def read_dipucr_archive(
    *, session=None, max_pages: int = MAX_ARCHIVE_PAGES, sleep=time.sleep,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read every result from the official Diputación hosted municipal archive."""
    session = session or requests.Session()
    response = session.get(ARCHIVE_URL, timeout=30, headers={"User-Agent": "homes-municipio-arenas/1.0"})
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    latest = parse_archive_page(response.text)
    form = soup.select_one("form")
    historical = soup.select_one("a.enlace_historico")
    if form is None or historical is None:
        raise ValueError("Official eTablon page no longer exposes its archive link")
    event = re.search(r"\{'([^']+)':'([^']+)'\}", historical.get("onclick", ""))
    if not event:
        raise ValueError("Cannot identify the official eTablon history action")
    payload = _form_payload(form)
    payload.update({event.group(1): event.group(2), "j_id20": "j_id20"})
    action = urljoin(response.url, form.get("action") or ARCHIVE_URL)
    response = session.post(action, data=payload, timeout=30, headers={"User-Agent": "homes-municipio-arenas/1.0", "Referer": ARCHIVE_URL})
    response.raise_for_status()
    history_soup = BeautifulSoup(response.text, "html.parser")
    history_form = history_soup.select_one("form")
    if history_form is None:
        raise ValueError("Official eTablon history response has no paging form")
    paging_payload = _form_payload(history_form)
    paging_action = urljoin(response.url, history_form.get("action") or ARCHIVE_URL)

    rows_by_id: dict[str, dict[str, Any]] = {item["id"]: item for item in latest}
    visited_pages: set[str] = set()
    pages = 0
    truncated = False
    while True:
        soup = BeautifulSoup(response.text, "html.parser")
        table = soup.select_one("table[id$='tabla_publicaciones']")
        if table is None:
            raise ValueError("Official eTablon archive page has no publication table")
        page_rows = parse_archive_page(response.text)
        if not page_rows and pages == 0:
            # The first response must explicitly be a valid, empty result table.
            if not table.select_one("td"):
                raise ValueError("Official eTablon archive result is not verifiably empty")
        for item in page_rows:
            rows_by_id.setdefault(item["id"], item)
        pages += 1
        pager = soup.select_one("table[id$='scroll_table']")
        next_pages = []
        if pager:
            for cell in pager.select("td[onclick]"):
                match = re.search(r"'page':\s*'([^']+)'", cell.get("onclick", ""))
                if match and match.group(1).isdigit():
                    next_pages.append(match.group(1))
        current = next((cell.get_text(strip=True) for cell in pager.select("td.rich-datascr-act")), None) if pager else None
        next_page = str(int(current) + 1) if current and str(int(current) + 1) in next_pages else None
        if not next_page:
            break
        if pages >= max_pages or next_page in visited_pages:
            truncated = True
            break
        visited_pages.add(next_page)
        payload = dict(paging_payload)
        payload.update({"AJAXREQUEST": "_viewRoot", "j_id20:scroll": next_page})
        sleep(0.1)
        response = session.post(
            paging_action,
            data=payload,
            timeout=30,
            headers={"User-Agent": "homes-municipio-arenas/1.0", "Referer": ARCHIVE_URL, "Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest"},
        )
        response.raise_for_status()
    return list(rows_by_id.values()), pages, truncated


class ArenasDeSanJuanAyuntamientoAdapter(AyuntamientoAdapter):
    """Union the municipal Gestiona board and Diputación's eTablon archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        current = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        truncated = current.truncated
        archive_pages = 0
        info_pages = 0
        records = {row["id"]: row for row in current.anuncios}
        try:
            archive, archive_pages, archive_truncated = read_dipucr_archive()
            truncated = truncated or archive_truncated
            for row in archive:
                records.setdefault(row["id"], row)
        except Exception:  # noqa: BLE001 - preserve municipal-board capture with explicit gap
            truncated = True
        try:
            infomancha, info_pages, info_truncated = read_infomancha_sections()
            truncated = truncated or info_truncated
            for row in infomancha:
                records.setdefault(row["id"], row)
        except Exception:  # noqa: BLE001 - preserve available sources with explicit gap
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=current.clicks + max(archive_pages - 1, 0) + info_pages,
            truncated=truncated,
        )

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl, "No verified public municipal planning/project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
