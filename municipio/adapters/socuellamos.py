"""Socuéllamos notice boards and official planning inventories."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://socuellamos.sedelectronica.es/board/"
LEGACY_URL = "https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=026"
PLANNING_PAGES = (
    "https://www.socuellamos.es/normas-subsidiarias-de-planeamiento",
    "https://www.socuellamos.es/modificaciones-de-las-normas-subsidiarias",
    "https://www.socuellamos.es/pau-programa-de-actuacion-urbanistica",
    "https://www.socuellamos.es/estudio-de-detalle",
    "https://www.socuellamos.es/plan-parcial-de-mejora",
)

_NUMERIC_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b")
_SPANISH_DATE = re.compile(r"\b(?:a\s+)?(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})\b", re.I)


def _approval_date(text: str) -> str | None:
    match = _NUMERIC_DATE.search(text)
    try:
        if match:
            year = int(match[3])
            if year < 100:
                year += 2000 if year < 70 else 1900
            return date(year, int(match[2]), int(match[1])).isoformat()
        match = _SPANISH_DATE.search(text)
        if not match:
            return None
        months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
                  "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
                  "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
        month = months.get(match[2].lower())
        return date(int(match[3]), month, int(match[1])).isoformat() if month else None
    except ValueError:
        return None


def _legacy_records(page: str, page_url: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for row in soup.select("tr.rich-table-row"):
        cells = [" ".join(cell.stripped_strings) for cell in row.select(":scope > td.rich-table-cell")]
        if len(cells) < 5 or not cells[0]:
            continue
        title = cells[0]
        description, origin, category, validity = cells[1:5]
        link = row.select_one("a.publicacion[onclick]")
        filename_match = re.search(r"['\"]nombreArchivo['\"]\s*:\s*['\"]([^'\"]+)", link.get("onclick", "")) if link else None
        document_name = filename_match.group(1) if filename_match else None
        identity = "|".join((title, description, origin, category, validity, document_name or ""))
        record_id = "socuellamos-etablon-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
        record: dict[str, Any] = {
            "id": record_id,
            "fuente": "etablon_dipucr",
            "fuente_tablero": "etablon_dipucr",
            "url": page_url,
            "titulo": title,
            "descripcion": description or None,
            "procedimiento": origin or None,
            "categoria": category or None,
            "vigencia": validity or None,
            "celdas": cells,
        }
        if document_name:
            record["documento"] = document_name
        dates = re.findall(r"\b(\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})\b", validity)
        month_lookup = {name.lower(): number for number, name in enumerate(
            ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}
        parsed_dates = []
        for day, month, year in dates:
            try:
                parsed_dates.append(date(int(year), month_lookup[month.lower()], int(day)).isoformat())
            except (ValueError, KeyError):
                continue
        if parsed_dates:
            record["fecha_inicio"] = parsed_dates[0]
            if len(parsed_dates) > 1:
                record["fecha_fin"] = parsed_dates[1]
        records.setdefault(record_id, record)
    return list(records.values())


def parse_planning_inventory(page: str, page_url: str) -> list[dict[str, Any]]:
    """Parse named planning rows while preserving explicit approval text."""
    soup = BeautifulSoup(page, "html.parser")
    output: dict[str, dict[str, Any]] = {}
    for row in soup.select("table tr"):
        cells = [" ".join(cell.stripped_strings) for cell in row.select(":scope > td, :scope > th")]
        if len(cells) < 2 or not any(cells):
            continue
        heading = " ".join(cells).lower()
        if "nombre" in heading and "aprob" in heading:
            continue
        title = next((cell for cell in cells if cell), "")
        if title.lower() in {"nº", "nombre", "nombre:"} or title.isdecimal():
            title = next((cell for cell in cells[1:] if cell), "")
        if not title:
            continue
        docs = [{"titulo": a.get_text(" ", strip=True) or title, "url": urljoin(page_url, a["href"])}
                for a in row.select("a[href]")]
        identity = page_url + "|" + title + "|" + "|".join(cells)
        rid = "socuellamos-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:16]
        approval = next((cell for cell in cells if re.search(r"aprob|resuelt|caducad", cell, re.I)), None)
        output.setdefault(rid, {
            "id": rid, "municipio": "Socuéllamos", "codigo_ine": "13078",
            "titulo": title, "tipo": "planeamiento_urbanistico",
            "fase": approval, "aprobacion_texto": approval,
            "fecha_aprob": _approval_date(approval or ""),
            "fecha": None, "fecha_publicacion": None, "url": page_url,
            "source": "ayuntamiento", "origen": "inventario_planeamiento_municipal",
            "documentos": docs, "publication_ready": False,
            "geometry_status": "No se publica geometría verificable en estos inventarios",
        })
    return list(output.values())


class SocuellamosAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal adapter; current Gestiona board uses the shared reader."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://socuellamos.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        current = read_board(board_url)
        rows = list(current.anuncios)
        seen = {row["id"] for row in rows}
        legacy_url = str(self.config.get("legacy_board_url") or LEGACY_URL)
        truncated = current.truncated
        clicks = current.clicks
        session = requests.Session()
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-socuellamos/1.0")}
        try:
            response = session.get(legacy_url, timeout=30, headers=headers)
            response.raise_for_status()
            page_rows = _legacy_records(response.text, response.url)
            if not page_rows:
                # This old board has no verified empty-state marker; do not treat
                # an unparseable response as proof that its archive is empty.
                truncated = True
            for row in page_rows:
                if row["id"] not in seen:
                    seen.add(row["id"])
                    rows.append(row)
            clicks += 1

            # Follow the public "Ver Histórico" control using its normal JSF
            # view-only form action. It changes the listing tab without posting
            # any data to the municipality.
            soup = BeautifulSoup(response.text, "html.parser")
            historic = soup.select_one("a.enlace_historico[onclick]")
            form = soup.select_one("form#j_id20")
            action = re.search(r"\{\s*['\"]([^'\"]+)['\"]\s*:\s*['\"]([^'\"]+)['\"]", historic.get("onclick", "")) if historic else None
            if historic and form and action:
                data: dict[str, str] = {}
                for control in form.select("input[name], select[name], textarea[name]"):
                    name = control.get("name")
                    if not name:
                        continue
                    if control.name == "select":
                        selected = control.select_one("option[selected]") or control.select_one("option")
                        data[name] = selected.get("value", "") if selected else ""
                    elif control.name == "textarea":
                        data[name] = control.get_text()
                    else:
                        data[name] = control.get("value", "")
                data[action.group(1)] = action.group(2)
                history = session.post(response.url, data=data, timeout=30, headers={**headers, "Referer": response.url})
                history.raise_for_status()
                historic_rows = _legacy_records(history.text, history.url)
                if not historic_rows:
                    truncated = True
                for row in historic_rows:
                    if row["id"] not in seen:
                        seen.add(row["id"])
                        rows.append(row)
                clicks += 1
                history_soup = BeautifulSoup(history.text, "html.parser")
                enabled_pager = history_soup.select(
                    ".rich-datascr .rich-datascr-button:not(.rich-datascr-button-dsbld)"
                )
                if enabled_pager:
                    # The old RichFaces pager exposes action tokens per page;
                    # preserve the partial rows instead of claiming completeness
                    # if its markup changes and cannot safely be followed.
                    truncated = True
        except requests.RequestException:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=rows,
                           clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        records: dict[str, dict[str, Any]] = {}
        pages_visited = []
        for url in PLANNING_PAGES:
            response = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
            response.raise_for_status()
            pages_visited.append(url)
            for record in parse_planning_inventory(response.text, response.url):
                records.setdefault(record["id"], record)
        rows = list(records.values())
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "sources": pages_visited, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
