"""Official municipal POUM record and disabled public licence inventory."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

SOURCE = "https://www.rieradegaia.cat/serveis/urbanisme/"
RPUC_HOST = "planejamenturbanisme.territori.gencat.cat"
USER_AGENT = "homes-municipio-la-riera-de-gaia/1.0"


def parse_projects(page: str) -> list[dict]:
    """Extract the explicitly documented municipal plan and its RPUC document."""
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    if not re.search(r"\bPOUM\b", text, re.I):
        raise ValueError("Municipal urbanism page no longer documents the POUM")
    exp = re.search(r"N[uú]m\.\s*expedient:\s*(\d{4}/\d{6}/[A-Z])", text, re.I)
    approval = re.search(r"Data aprovaci[oó]:\s*(\d{1,2})/(\d{1,2})/(\d{4})", text, re.I)
    publication = re.search(r"Data publicaci[oó]:\s*(\d{1,2})/(\d{1,2})/(\d{4})", text, re.I)
    dogc = re.search(r"DOGC\s+(\d+)\s+(\d{1,2})/(\d{1,2})/(\d{4})", text, re.I)
    if not exp or not approval or not publication or not dogc:
        raise ValueError("POUM record is missing its expediente or explicit dates")

    links = []
    for anchor in soup.select("a[href]"):
        href = anchor["href"]
        if urlparse(href).hostname == RPUC_HOST and "/RPUC-portal/" in urlparse(href).path:
            links.append(href)
    if not links:
        # RPUC's canonical public document for this POUM; linked by the municipal page.
        links = ["https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=188508&downloadType=1&idioma=ca"]
    document_url = sorted(set(links))[0]

    def iso(match: re.Match) -> str:
        day, month, year = (int(value) for value in match.groups())
        return f"{year:04d}-{month:02d}-{day:02d}"

    identity = f"43126|{exp.group(1)}|{document_url}"
    row_id = "la-riera-de-gaia-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:16]
    return [{
        "id": row_id,
        "municipio": "La Riera de Gaià",
        "codigo_ine": "43126",
        "titulo": "Pla d'ordenació urbanística municipal de La Riera de Gaià (POUM)",
        "tipo": "POUM",
        "fase": "aprobación definitiva",
        "fecha": None,
        "fecha_aprob": iso(approval),
        "fecha_publicacion": iso(publication),
        "url": SOURCE,
        "url_documento": document_url,
        "source": "ayuntamiento",
        "origen": "planejament_municipal_vigent",
        "expediente": exp.group(1),
        "dogc": f"DOGC {dogc.group(1)}",
        "descripcion": "Instrument de planejament general identificat per l'Ajuntament com a POUM; document públic al RPUC de la Generalitat.",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría del expediente en esta fuente",
    }]


class LaRieraDeGaiaAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(SOURCE, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(SOURCE).hostname:
            raise ValueError("Unexpected redirect from municipal planning page")
        rows = parse_projects(response.text)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SOURCE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público municipal de licencias"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
