"""Portillo municipal planning inventory and shared Gestiona announcement board."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
    "?bInfoPublica=N&provincia=47&municipio=122"
)
PLANNING_HOST = "servicios.jcyl.es"
USER_AGENT = "homes-municipio-portillo/1.0"
DATE_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
OFFSET_RE = re.compile(r"pager\.offset=(\d+)")
TOTAL_RE = re.compile(r"Mostrando resultados\s*(\d+)-(\d+)\s*de\s*(\d+)", re.I)


def _iso(value: str) -> str | None:
    value = value.strip()
    if not DATE_RE.fullmatch(value):
        return None
    try:
        return date.fromisoformat(f"{value[6:10]}-{value[3:5]}-{value[:2]}").isoformat()
    except ValueError:
        return None


def parse_planning_page(page: str, page_url: str = PLANNING_URL) -> tuple[list[dict], int | None, int | None]:
    """Parse one PLAU page and return records, next offset and advertised total."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict] = []
    for row in soup.select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 6:
            continue
        values = [cell.get_text(" ", strip=True) for cell in cells[:6]]
        instrument, type_name, publication_raw, agreement_raw, title, _ = values
        if not title or not (instrument or type_name):
            continue
        doc_id = None
        for link in cells[5].select("a[href]"):
            match = re.search(r"[?&]cDocId=(\d+)", link["href"])
            if match:
                doc_id = match.group(1)
                break
        if not doc_id:
            # Some PLAU entries have no document attachments. Preserve the
            # published inventory row and derive identity from its source fields.
            doc_id = "row-" + hashlib.sha256(
                "|".join((instrument, type_name, publication_raw, agreement_raw, title)).encode()
            ).hexdigest()[:20]
        detail = next((a.get("href") for a in cells[5].select("a[href]") if "openDocuIndice.do" in a["href"]), None)
        files = next((a.get("href") for a in cells[5].select("a[href]") if "ldoc_files.do" in a["href"]), None)
        if detail:
            detail = re.sub(r";jsessionid=[^?]+", "", detail)
        if files:
            files = re.sub(r";jsessionid=[^?]+", "", files)
        record_id = "portillo-plau-" + hashlib.sha256(doc_id.encode()).hexdigest()[:20]
        records.append({
            "id": record_id,
            "municipio": "Portillo",
            "codigo_ine": "47122",
            "titulo": title,
            "tipo": type_name,
            "instrumento": instrument,
            "fecha_publicacion": _iso(publication_raw),
            "fecha_acuerdo": _iso(agreement_raw),
            "url": urljoin(page_url, detail or page_url),
            "inventory_url": page_url,
            "url_archivos": urljoin(page_url, files) if files else None,
            "documento_id": doc_id,
            "source": "ayuntamiento",
            "origen": "archivo_planeamiento_plau_jcyl",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El PLAU no publica geometría asociada a estos registros.",
        })

    total_match = TOTAL_RE.search(soup.get_text(" ", strip=True))
    total = int(total_match.group(3)) if total_match else None
    next_offset = None
    for link in soup.select("a.rnavLink[onclick]"):
        match = OFFSET_RE.search(link["onclick"])
        if match:
            next_offset = int(match.group(1))
            break
    return records, next_offset, total


class PortilloAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://portillo.es")

    def _planning_records(self) -> tuple[list[dict], int]:
        url = str(self.config.get("planning_url") or PLANNING_URL)
        if urlparse(url).hostname != PLANNING_HOST:
            raise ValueError("El inventario PLAU debe ser el dominio oficial servicios.jcyl.es")
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        all_rows: dict[str, dict] = {}
        seen_offsets: set[int] = set()
        pages = 0
        next_url = url
        while next_url:
            response = session.get(next_url, timeout=35)
            response.raise_for_status()
            if urlparse(response.url).hostname != PLANNING_HOST:
                raise ValueError("Redirección inesperada fuera del inventario oficial PLAU")
            rows, offset, total = parse_planning_page(response.text, response.url)
            if pages == 0 and not rows:
                raise ValueError("El PLAU no devolvió registros municipales verificables")
            pages += 1
            for record in rows:
                all_rows.setdefault(record["id"], record)
            if offset is None:
                next_url = ""
            else:
                if offset in seen_offsets or (total is not None and offset >= total):
                    raise ValueError("Paginación PLAU repetida o inconsistente")
                seen_offsets.add(offset)
                parsed = urlparse(PLANNING_URL)
                query = parse_qs(parsed.query)
                query.update({"pager.size": ["15"], "pager.reload": ["no"], "urlResults": ["searchVPubDocMuniPlau.do"], "pager.offset": [str(offset)]})
                next_url = parsed._replace(query=urlencode(query, doseq=True)).geturl()
            if total is not None and len(all_rows) >= total:
                next_url = ""
            if pages > 100:
                raise ValueError("PLAU excede el límite defensivo de 100 páginas")
        return list(all_rows.values()), pages

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        rows, pages = self._planning_records()
        result = self._write(out_jsonl, rows)
        return {**result, "pages": pages, "coverage": "all_public_plau_records_including_historical"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, []) | {"status": "disabled", "reason": "No se verificó un registro público fiable de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
