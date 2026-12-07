"""Official Rueda notice board (Gestiona) and indexed urban-planning feed (PLAU)."""
from __future__ import annotations

import json
import hashlib
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLAU_URL = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
    "?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3"
    "&provincia=47&municipio=139"
)
PLAU_HOST = "servicios.jcyl.es"
MAX_PLAU_PAGES = 100


def _iso_date(value: str) -> str | None:
    value = " ".join((value or "").split())
    if not value:
        return None
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_plau_page(source: str, page_url: str = PLAU_URL) -> tuple[list[dict], int | None, bool]:
    """Parse one PLAU page and return records, next offset and pager presence."""
    soup = BeautifulSoup(source, "html.parser")
    table = soup.select_one("table.cuadroAplicacion")
    if table is None:
        raise ValueError("PLAU response has no results table")

    rows = []
    for tr in table.select("tr"):
        cells = tr.select("td")
        if len(cells) < 6:
            continue
        title = cells[4].get_text(" ", strip=True)
        date_pub = _iso_date(cells[2].get_text(" ", strip=True))
        date_agreement = _iso_date(cells[3].get_text(" ", strip=True))
        book_node = cells[0].select_one("span[title]")
        type_node = cells[1].select_one("span[title]")
        open_link = cells[5].select_one('a[href*="ldoc_files.do"]')
        if open_link is None:
            open_link = cells[5].select_one("a[rel='lyteframe']")
        if not title:
            continue
        match = re.search(r"doOpen\('([^']+)',\s*'([^']+)'\)", str(cells[5]))
        bulletin_match = re.search(r"doGoBoletin\('([^']+)',\s*'([^']+)'\)", str(cells[2]))
        doc_id = match.group(1) if match else None
        public_ref = match.group(2) if match else None
        if not doc_id and bulletin_match:
            doc_id = bulletin_match.group(1)
            public_ref = bulletin_match.group(2)
        if not doc_id:
            id_match = re.search(r"[?&]cDocId=(\d+)", str(cells[5]))
            doc_id = id_match.group(1) if id_match else None
        if not doc_id:
            # Some PLAU index rows omit both document buttons; use their visible
            # source fields for a deterministic identity rather than drop a row.
            doc_id = "row-" + hashlib.sha256(
                "|".join((book_node.get_text(" ", strip=True) if book_node else "",
                          type_node.get_text(" ", strip=True) if type_node else "",
                          date_pub or "", title)).encode("utf-8")
            ).hexdigest()[:20]
        files_url = urljoin(page_url, open_link.get("href", "")) if open_link else None
        if not files_url and doc_id and not doc_id.startswith("row-"):
            files_url = f"https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId={doc_id}"
        if files_url:
            files_url = re.sub(r";jsessionid=[^?]+", "", files_url)
        if files_url and "servicios.jcyl.es" not in files_url:
            raise ValueError("Unexpected PLAU attachment host")
        book = book_node.get("title", "").strip() if book_node else ""
        instrument = type_node.get("title", "").strip() if type_node else ""
        rows.append({
            "id": f"plau-47139-{doc_id}",
            "municipio": "Rueda",
            "codigo_ine": "47139",
            "titulo": title,
            "tipo": "planeamiento_urbanistico" if book == "Planeamiento urbanístico" else "gestion_urbanistica",
            "libro": book,
            "instrumento": instrument,
            "fecha_publicacion": date_pub,
            "fecha_acuerdo": date_agreement,
            "url": files_url or page_url,
            "inventory_url": page_url,
            "documento_id": doc_id,
            "referencia": public_ref,
            "documentos": ([{"titulo": "Ficheros del documento PLAU", "url": files_url}] if files_url else []),
            "source": "ayuntamiento",
            "origen": "archivo_planeamiento_plau",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })

    pager = soup.select_one(".rnav")
    if not pager:
        return rows, None, False
    # PLAU shows a numeric range such as "1-15" and the "Siguiente" link.
    current = pager.select_one(".rnavCurr")
    next_link = next((a for a in pager.select("a") if "Siguiente" in a.get_text(" ", strip=True)), None)
    if current and next_link:
        bounds = re.search(r"(\d+)\s*-\s*(\d+)", current.get_text(" ", strip=True))
        offset_match = re.search(r"pager\.offset=(\d+)", next_link.get("onclick", ""))
        if bounds and offset_match:
            return rows, int(offset_match.group(1)), True
    return rows, None, True


class RuedaAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal adapter; notice-board capture delegates to shared Gestiona reader."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))

    @staticmethod
    def _write(path: Path, records: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {"count": len(records), "written": len(records), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        output: list[dict] = []
        seen: set[str] = set()
        offset = 0
        page_count = 0
        session = requests.Session()
        while True:
            page_url = PLAU_URL if offset == 0 else (
                "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
                f"?pager.size=15&pager.reload=no&municipio=139&provincia=47&bInfoPublica=N"
                f"&urlResults=searchVPubDocMuniPlau.do&pager.sortname=fPublicacion"
                f"&pager.sortindex=-3&pager.offset={offset}"
            )
            response = session.get(page_url, timeout=30, headers={"User-Agent": "homes-municipio-rueda/1.0"})
            response.raise_for_status()
            if response.url.split("/")[2] != PLAU_HOST:
                raise ValueError("Unexpected PLAU redirect")
            records, next_offset, has_pager = parse_plau_page(response.text, response.url)
            if not records:
                raise ValueError(f"PLAU page {page_count + 1} yielded no records")
            page_count += 1
            for record in records:
                if record["id"] not in seen:
                    seen.add(record["id"])
                    output.append(record)
            if next_offset is None:
                break
            if page_count >= MAX_PLAU_PAGES or next_offset <= offset:
                raise ValueError("PLAU pagination limit or loop detected")
            offset = next_offset
        result = self._write(out_jsonl, output)
        return {**result, "pages": page_count, "coverage": "all_indexed_plau_records", "truncated": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
