"""Official planning archive adapter for El Hoyo de Pinares.

The municipal planning page links to the Junta de Castilla y León's public
PLAU archive, which exposes the municipality's current planning inventory.
Notices are read by the shared Gestiona reader configured in the manifest.
"""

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


PLANNING_URL = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
    "?bInfoPublica=N&provincia=05&municipio=102"
)
PLANNING_SOURCE = "https://www.elhoyodepinares.es/ayuntamiento/urbanismo/"
_DATE = re.compile(r"^\d{1,2}/\d{1,2}/\d{4}$")


def _iso_date(value: str) -> str | None:
    value = value.strip()
    if not _DATE.fullmatch(value):
        return None
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_planning_inventory(page: str, source_url: str = PLANNING_URL) -> list[dict]:
    """Parse all rows in the municipality-specific official planning list."""
    soup = BeautifulSoup(page, "html.parser")
    table = next(
        (table for table in soup.select("table") if "Título" in table.get_text(" ", strip=True)),
        None,
    )
    if table is None:
        raise ValueError("La respuesta no contiene el listado de documentos PLAU")

    rows: dict[str, dict] = {}
    for tr in table.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in tr.find_all(["td", "th"], recursive=False)]
        if len(cells) < 5 or cells[0].strip().lower() in {"libro", "instrumento"}:
            continue
        # Current JCyL list columns: book, instrument, publication date,
        # agreement date, title. The final document link carries cDocId.
        title = cells[4]
        if not title:
            continue
        links = [
            re.sub(r";jsessionid=[^?]*", "", urljoin(source_url, a.get("href", "")))
            for a in tr.select("a[href]")
        ]
        doc_link = next((u for u in links if "cDocId=" in u), source_url)
        doc_id_match = re.search(r"cDocId=(\d+)", doc_link)
        identity = doc_id_match.group(1) if doc_id_match else hashlib.sha256(
            f"{cells[0]}|{cells[1]}|{title}".encode("utf-8")
        ).hexdigest()[:20]
        rows.setdefault(
            identity,
            {
                "id": f"jcyl-plau-05102-{identity}",
                "municipio": "El Hoyo de Pinares",
                "codigo_ine": "05102",
                "titulo": title,
                "tipo": "planeamiento_urbanistico" if cells[0].upper() == "PU" else "gestion_urbanistica",
                "instrumento": cells[1],
                "fecha_publicacion": _iso_date(cells[2]),
                "fecha_acuerdo": _iso_date(cells[3]),
                "url": doc_link,
                "source": "junta_castilla_y_leon_plau",
                "origen": "archivo_planeamiento_municipal_vigente",
                "documentos": [{"titulo": title, "url": doc_link}],
            },
        )
    if not rows:
        raise ValueError("El inventario PLAU no contiene documentos reconocibles")
    return list(rows.values())


class ElHoyoDePinaresAyuntamientoAdapter(AyuntamientoAdapter):
    """Public planning inventory and empty licensed-permit feed."""

    def _fetch(self, url: str) -> str:
        response = requests.get(
            url,
            timeout=30,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-el-hoyo-de-pinares/1.0")},
        )
        response.raise_for_status()
        return response.text

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(path.suffix + ".tmp")
        temp.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        temp.replace(path)
        return {"status": "ok", "rows": len(rows)}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        url = str(self.config.get("planning_url") or PLANNING_URL)
        rows = parse_planning_inventory(self._fetch(url), url)
        return self._write(out_jsonl, rows)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self.update_proyectos(out_jsonl, Path(out_jsonl).with_name("proyectos_state.json"))

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write(out_jsonl, [])

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])
