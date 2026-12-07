"""Official SITEX planning inventory adapter for Talayuela (Cáceres)."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

SITEX_INDEX = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
USER_AGENT = "homes-municipio-talayuela/1.0"


def _iso_dmy(value: str) -> str | None:
    match = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", value)
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_planning_index(document: str, index_url: str = SITEX_INDEX) -> list[dict[str, Any]]:
    """Extract every explicitly Talayuela-scoped figure from the SITEX register."""
    soup = BeautifulSoup(document, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    found_register_rows = False
    for row in soup.select("tr[id^='figura_']"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 6:
            continue
        found_register_rows = True
        reference, deposit, instrument, municipality, status = [
            cell.get_text(" ", strip=True) for cell in cells[:5]
        ]
        # SITEX also has comarca-wide instruments listing Talayuela among many
        # municipalities. Keep records explicitly registered to this town.
        if municipality.casefold() != "talayuela":
            continue
        link = cells[5].find("a", href=True)
        if not link:
            raise ValueError(f"SITEX figure {reference} has no detail URL")
        detail_url = urljoin(index_url, link["href"])
        match = re.search(r"[?&]ptofigura=(\d+)", detail_url)
        if not match or not detail_url.startswith("https://sitex.juntaex.es/SITEX/"):
            raise ValueError(f"Unexpected SITEX detail URL for {reference}")
        record_id = "talayuela-sitex-" + match.group(1)
        records[record_id] = {
            "id": record_id,
            "municipio": "Talayuela",
            "codigo_ine": "10180",
            "titulo": f"{instrument} — {reference}",
            "tipo": "figura de planeamiento urbanístico",
            "fase": status or None,
            "url": detail_url,
            "inventory_url": index_url,
            "source": "ayuntamiento",
            "origen": "SITEX_RIPU",
            "referencia": reference,
            "instrumento": instrument,
            "estado_registro": status or None,
            "fecha_deposito": _iso_dmy(deposit),
            "publication_ready": False,
            "geometry_status": "No se comprobó geometría asociada a la figura",
            "lat": None,
            "lon": None,
            "geometry": None,
        }
    if not found_register_rows:
        raise ValueError("SITEX register rows are missing; refusing an empty snapshot")
    if not records:
        raise ValueError("SITEX register has no Talayuela figures")
    return list(records.values())


class TalayuelaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.talayuela.es")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(SITEX_INDEX, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=45) as response:
            if not response.geturl().startswith("https://sitex.juntaex.es/SITEX/"):
                raise ValueError("Unexpected redirect from SITEX register")
            raw = response.read(6_000_001)
            if len(raw) > 6_000_000:
                raise ValueError("SITEX register exceeds bounded response size")
            rows = parse_planning_index(raw.decode(response.headers.get_content_charset() or "utf-8"))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {
            "status": "ok",
            "rows": len(rows),
            "source": SITEX_INDEX,
            "coverage": "all explicitly Talayuela-scoped figures in SITEX register snapshot",
            "publication_ready": False,
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _disabled_licencias(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias concedidas"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled_licencias(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled_licencias(out_jsonl)
