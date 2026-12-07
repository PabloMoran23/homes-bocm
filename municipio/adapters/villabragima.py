"""Villabrágima adapter: Gestiona notices and the official regional planning register."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLAU_MUNICIPALITY_URL = (
    "https://servicios.jcyl.es/PlanPublica/"
    "searchVPubDocMuniPlau.do?bInfoPublica=N&pager.sortname=fPublicacion"
    "&pager.sortindex=-3&provincia=47&municipio=197&filtroSelDoc=TODOS"
    "&bIncluirHist=S"
)
PLAU_PROVINCE_URL = "https://servicios.jcyl.es/PlanPublica/lmuni_plau.do?provincia=47"
USER_AGENT = "homes-municipio-villabragima/1.0"


def _iso_date(value: str) -> str | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_plau_inventory(page: str, page_url: str = PLAU_MUNICIPALITY_URL) -> list[dict]:
    """Parse the municipality's currently listed PLAU documents, preserving source fields."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    for row in soup.select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 5:
            continue
        values = [cell.get_text(" ", strip=True) for cell in cells]
        if not values[2] or not re.fullmatch(r"\d{2}/\d{2}/\d{4}", values[2]):
            continue
        title = values[4]
        if not title:
            continue
        first_link = row.select_one('a[onclick*="doGoBoletin"]')
        doc_match = re.search(r"doGoBoletin\('?(\d+)", first_link.get("onclick", "")) if first_link else None
        doc_id = doc_match.group(1) if doc_match else None
        document_links = [urljoin(page_url, a["href"]) for a in row.select("a[href]") if a["href"].startswith("/")]
        identity = doc_id or "|".join((values[0], values[1], values[2], title))
        key = "villabragima-plau-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        record = {
            "id": key,
            "municipio": "Villabrágima",
            "codigo_ine": "47197",
            "titulo": title,
            "tipo": "planeamiento y gestión urbanística",
            "instrumento": values[1],
            "categoria_original": values[0],
            "historico": bool(row.select_one('img[alt*="Histórico"], img[alt*="Historico"]')),
            "fecha_publicacion": _iso_date(values[2]),
            "fecha_acuerdo": _iso_date(values[3]),
            "url": urljoin(page_url, f"openDocuIndice.do?cDocId={doc_id}") if doc_id else page_url,
            "documentos": document_links,
            "source": "PLAU Castilla y León",
            "inventory_url": page_url,
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        if doc_id:
            record["documento_id"] = doc_id
            record["boletin_url"] = f"https://servicios.jcyl.es/PlanPublica/viewNoticia.do?cNoticiaId=0&cDocId={doc_id}"
        records.setdefault(key, record)
    return list(records.values())


class VillabragimaAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal adapter; announcements use the shared Gestiona reader."""

    def _write_projects(self, out_jsonl: Path) -> dict:
        session = requests.Session()
        headers = {"User-Agent": USER_AGENT}
        # PLAU is a JSF/JSP session application: initialize its public session
        # from the province index before requesting the municipality listing.
        session.get(PLAU_PROVINCE_URL, timeout=45, headers=headers).raise_for_status()
        response = session.get(
            PLAU_MUNICIPALITY_URL,
            timeout=45,
            headers={**headers, "Referer": PLAU_PROVINCE_URL},
        )
        response.raise_for_status()
        if not re.search(r"\b47197\b", response.text) or "VILLABRÁGIMA" not in response.text.upper():
            raise ValueError("PLAU response did not identify Villabrágima (INE 47197)")
        rows = parse_plau_inventory(response.text, response.url)
        if not rows:
            raise ValueError("PLAU contained no parseable Villabrágima documents")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "current_plau_inventory"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        result = self._write_projects(out_jsonl)
        Path(state_path).parent.mkdir(parents=True, exist_ok=True)
        Path(state_path).write_text(json.dumps({"source": PLAU_MUNICIPALITY_URL, "rows": result["count"]}, indent=2), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
