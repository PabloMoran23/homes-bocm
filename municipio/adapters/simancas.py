"""Simancas notices use the shared Gestiona reader; PLAU supplies planning records."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import read_board

PLANNING_URL = "https://servicios.jcyl.es/PlanPublica/lplanes.plau?municipio=47161&bIncluirHist=S"
PLANNING_HOST = "https://servicios.jcyl.es/PlanPublica/"
PAGE_SIZE = 15
DATE = re.compile(r"^\d{1,2}/\d{1,2}/\d{4}$")


def _iso_date(value: str) -> str | None:
    value = value.strip()
    if not DATE.fullmatch(value):
        return None
    return datetime.strptime(value, "%d/%m/%Y").date().isoformat()


def parse_planning_page(page: str) -> list[dict[str, str | None]]:
    """Parse one official PLAU result page; do not infer missing dates."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.cuadroAplicacion")
    if table is None:
        raise ValueError("PLAU response has no planning results table")
    records = []
    for row in table.select("tr"):
        cells = row.select("td")
        if len(cells) < 5:
            continue
        instrument = cells[1].get_text(" ", strip=True)
        publication_cell = cells[2]
        publication = publication_cell.get_text(" ", strip=True)
        agreement = cells[3].get_text(" ", strip=True)
        title = cells[4].get_text(" ", strip=True)
        if not title:
            continue
        anchor = publication_cell.select_one("a[onclick]")
        match = re.search(r"doGoBoletin\(['\"](\d+)['\"],\s*['\"]([^'\"]+)['\"]", anchor.get("onclick", "")) if anchor else None
        if match:
            document_id, code = match.groups()
            detail_url = urljoin(PLANNING_HOST, f"openBoletinDoc.do?cDocId={document_id}")
        else:
            # Older archive entries have no BOCyL publication link; PLAU exposes
            # their official document index through the row's file links.
            index_link = row.select_one('a[href*="openDocuIndice.do?cDocId="]')
            index_match = re.search(r"cDocId=(\d+)", index_link.get("href", "")) if index_link else None
            if not index_match:
                raise ValueError(f"PLAU record lacks its official identifier: {title}")
            document_id = index_match.group(1)
            code = None
            detail_url = urljoin(PLANNING_HOST, f"openDocuIndice.do?cDocId={document_id}")
        attachment_link = row.select_one('a[href*="ldoc_files.do?cDocId="]')
        records.append({
            "id": f"simancas-plau-{document_id}",
            "municipio": "Simancas",
            "codigo_ine": "47161",
            "titulo": title,
            "tipo": "planeamiento urbanístico",
            "instrumento": instrument,
            "fecha_publicacion": _iso_date(publication),
            "fecha_acuerdo": _iso_date(agreement),
            "url": detail_url,
            "adjuntos": [urljoin(PLANNING_HOST, attachment_link.get("href"))] if attachment_link else [],
            "inventory_url": PLANNING_URL,
            "codigo_documento": code,
            "source": "archivo_planeamiento_jcyl",
            "origen": "PLAU",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    return records


class SimancasAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipal notice board and official planning archive."""

    def read_anuncios(self, board_url: str):
        return read_board(board_url)

    def _planning_records(self) -> list[dict]:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-simancas/1.0"}
        response = session.get(PLANNING_URL, timeout=30, headers=headers)
        response.raise_for_status()
        first = response.text
        first_text = BeautifulSoup(first, "html.parser").get_text(" ", strip=True)
        if "Código INE: 47161" not in first_text:
            raise ValueError("PLAU did not confirm municipality INE 47161")
        count_match = re.search(r"Mostrando resultados\s+\d+\s*-\s*\d+\s+de\s+(\d+)", first_text, re.I)
        if not count_match:
            raise ValueError("PLAU did not expose a total result count")
        total_records = int(count_match.group(1))
        records: dict[str, dict] = {}
        pages = (total_records + PAGE_SIZE - 1) // PAGE_SIZE
        for page_no in range(pages):
            if page_no == 0:
                html = first
            else:
                offset = page_no * PAGE_SIZE
                url = urljoin(PLANNING_HOST, "searchVPubDocMuniPlau.do")
                params = {
                    "pager.size": PAGE_SIZE,
                    "pager.reload": "no",
                    "municipio": "161",
                    "provincia": "47",
                    "bInfoPublica": "N",
                    "bIncluirHist": "S",
                    "urlResults": "searchVPubDocMuniPlau.do",
                    "pager.sortname": "fPublicacion",
                    "pager.sortindex": "-3",
                    "pager.offset": offset,
                }
                result = session.get(url, params=params, timeout=30, headers=headers)
                result.raise_for_status()
                html = result.text
            rows = parse_planning_page(html)
            if page_no and not rows:
                raise ValueError(f"PLAU page {page_no + 1} was empty before the archive end")
            for record in rows:
                records.setdefault(record["id"], record)
        if len(records) != total_records:
            raise ValueError(f"PLAU exposed {total_records} records but parsed {len(records)}")
        return list(records.values())

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
