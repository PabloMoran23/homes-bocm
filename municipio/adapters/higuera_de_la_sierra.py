"""Adapter shell for Higuera de la Sierra's official Gestiona e-office."""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://www.juntadeandalucia.es/medioambiente/daepu/"
MUNICIPIO = "HIGUERA DE LA SIERRA"


def _get(session: requests.Session, url: str, *, timeout: int) -> requests.Response:
    last_error = None
    for attempt in range(3):
        try:
            response = session.get(url, timeout=timeout)
            response.raise_for_status()
            return response
        except requests.RequestException as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(0.5 * (attempt + 1))
    raise last_error


def parse_planning_page(html: str, page_url: str) -> list[dict]:
    """Extract only Higuera entries from the Junta's planning-resolution table."""
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table")
    if table is None:
        raise ValueError(f"Planning list has no table: {page_url}")
    records = []
    for row in table.select("tr"):
        cells = [" ".join(cell.stripped_strings) for cell in row.select("td")]
        if len(cells) < 10 or cells[4].upper() != MUNICIPIO:
            continue
        title, resolution_date, expediente = cells[1], cells[7], cells[8]
        date_match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", resolution_date)
        date_iso = None
        if date_match:
            day, month, year = (int(value) for value in date_match.groups())
            try:
                from datetime import date
                date_iso = date(year, month, day).isoformat()
            except ValueError:
                pass
        detail = row.select_one("a[href]")
        if detail is None:
            continue
        detail_url = urljoin(page_url, detail["href"])
        identity = detail_url.split("/resolucions/")[-1].split(";")[0]
        record_id = "daepu-higuera-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
        records.append({
            "id": record_id,
            "municipio": "Higuera de la Sierra",
            "codigo_ine": "21038",
            "titulo": title,
            "tipo": "resolución ambiental de instrumento de planeamiento",
            "fecha_acuerdo": date_iso,
            "expediente": expediente,
            "descripcion": f"{cells[6]}; órgano tramitador: {cells[0]}",
            "url": detail_url,
            "inventory_url": page_url,
            "source": "Junta de Andalucía - DAEPu",
            "origen": "resoluciones_ambientales_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    return records


def _planning_documents(detail_url: str, session: requests.Session) -> list[dict[str, str]]:
    response = _get(session, detail_url, timeout=45)
    soup = BeautifulSoup(response.text, "html.parser")
    documents = []
    for row in soup.select("table tr"):
        cells = [" ".join(cell.stripped_strings) for cell in row.select("td")]
        link = row.select_one('a[href*="downloadFile/"]')
        if len(cells) >= 3 and link:
            documents.append({
                "tipo": cells[0],
                "fecha": _date_iso(cells[1]),
                "url": urljoin(detail_url, link["href"]),
            })
    return documents


def _date_iso(value: str) -> str | None:
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
    if not match:
        return None
    from datetime import date
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


class HigueraDeLaSierraAdapter(AyuntamientoAdapter):
    """The notice board is read by ``municipio.gestiona_board``."""

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-planning/1.0"})
        rows: dict[str, dict] = {}
        first_url = f"{PLANNING_URL}?page=1&size=1000"
        response = _get(session, first_url, timeout=60)
        soup = BeautifulSoup(response.text, "html.parser")
        text = soup.get_text(" ", strip=True)
        pages_match = re.search(r"Página\s+1\s+de\s+(\d+)", text)
        if not pages_match:
            raise ValueError("Planning list page count is missing")
        pages = int(pages_match.group(1))
        for page in range(1, pages + 1):
            page_url = f"{PLANNING_URL}?page={page}&size=1000"
            page_response = response if page == 1 else _get(session, page_url, timeout=60)
            for record in parse_planning_page(page_response.text, page_url):
                records = _planning_documents(record["url"], session)
                record["documentos"] = records
                rows[record["id"]] = record
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows.values()), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "pages": pages, "source": PLANNING_URL,
                "publication_ready": False, "coverage": "official_planning_environmental_resolutions"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
