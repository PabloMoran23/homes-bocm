"""Municipal planning inventory for Quintanar de la Sierra, Burgos."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PLAU_URL = (
    "https://servicios.jcyl.es/PlanPublica/"
    "searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=09&municipio=289"
)
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_DOC_ID = re.compile(r"do(?:GoBoletin|Open)\('?(\d+)'?,\s*'?(09289-PU-[0-9-]+)'?\)")


def _iso_date(value: str) -> str | None:
    match = _DATE.fullmatch(value.strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_plau_inventory(page: str) -> list[dict]:
    """Parse all published records on the official municipality PLAU page."""
    soup = BeautifulSoup(page, "html.parser")
    heading = soup.find(string=re.compile(r"QUINTANAR DE LA SIERRA", re.I))
    if not heading or "09289" not in page:
        raise ValueError("PLAU response does not identify Quintanar de la Sierra (09289)")

    records: dict[str, dict] = {}
    for row in soup.select("tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        if len(cells) < 5 or cells[0].get_text(" ", strip=True) != "PU":
            continue
        publication = _iso_date(cells[2].get_text(" ", strip=True))
        approval = _iso_date(cells[3].get_text(" ", strip=True))
        title = cells[4].get_text(" ", strip=True)
        if not title:
            continue
        identifiers = []
        for link in row.select("a[onclick]"):
            match = _DOC_ID.search(link.get("onclick", ""))
            if match:
                identifiers.append((match.group(1), match.group(2)))
        if not identifiers:
            continue
        document_id, source_key = identifiers[0]
        source_url = PLAU_URL
        record_id = "quintanar-de-la-sierra-plau-" + source_key.lower()
        record = {
            "id": record_id,
            "municipio": "Quintanar de la Sierra",
            "codigo_ine": "09289",
            "titulo": title,
            "tipo": cells[1].get_text(" ", strip=True),
            "fase": "publicado en PLAU",
            "fecha": publication,
            "fecha_publicacion": publication,
            "fecha_aprob": approval,
            "url": source_url,
            "url_documento": f"https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId={document_id}",
            "source": "ayuntamiento",
            "origen": "plau_junta_castilla_y_leon",
            "plau_id": source_key,
            "descripcion": title,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No verified project geometry available in PLAU record",
        }
        records.setdefault(record_id, record)
    if not records:
        raise ValueError("PLAU page contains no published planning records for Quintanar")
    return list(records.values())


class QuintanarDeLaSierraAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://quintanardelasierra.sedelectronica.es")

    @staticmethod
    def _write(path: Path, records: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
            encoding="utf-8",
        )
        return {"status": "ok", "rows": len(records), "source": PLAU_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        request = Request(PLAU_URL, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-quintanar-de-la-sierra/1.0")})
        with urlopen(request, timeout=30) as response:
            if response.status != 200 or "servicios.jcyl.es" not in response.geturl():
                raise ValueError("Unexpected response from the official PLAU source")
            body = response.read(4_000_001)
            if len(body) > 4_000_000:
                raise ValueError("PLAU page exceeds bounded response size")
            records = parse_plau_inventory(body.decode(response.headers.get_content_charset() or "utf-8"))
        return self._write(out_jsonl, records)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
