"""Adapter shell for Viana do Bolo's public municipal portal.

The notice board is Gestiona and is read by the shared ``gestiona_board``
reader. Project and licence capture remain disabled in the manifest because
no reliable municipal feed for either has been verified.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_SOURCE = (
    "https://vivendaeinfraestruturas.xunta.gal/transparencia/"
    "procedementos-informacion-publica/urbanismo-territorio"
)
SIOTUGA_SOURCE = "https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES"
USER_AGENT = "homes-municipio-viana-do-bolo/1.0"


def parse_projects(page: str, source_url: str = PLANNING_SOURCE) -> list[dict[str, Any]]:
    """Extract the municipality's named plan and its explicit official links."""
    soup = BeautifulSoup(page, "html.parser")
    heading = next(
        (
            node
            for node in soup.find_all("p")
            if "plan básico municipal do concello de viana do bolo" in node.get_text(" ", strip=True).lower()
        ),
        None,
    )
    if heading is None:
        raise ValueError("Xunta planning feed no longer contains Viana do Bolo's named plan")
    links_list = heading.find_next_sibling("ul")
    if links_list is None:
        raise ValueError("Xunta planning feed has no link list for Viana do Bolo's plan")
    links = links_list.find_all("a", href=True)
    dog = next((a for a in links if "(DOG)" in a.get_text(" ", strip=True)), None)
    documents = next((a for a in links if "documentación" in a.get_text(" ", strip=True).lower()), None)
    if dog is None or documents is None:
        raise ValueError("Xunta planning feed lacks the DOG notice or plan documents")
    dog_url, documents_url = dog["href"], documents["href"]
    if urlparse(dog_url).hostname != "www.xunta.gal" or urlparse(documents_url).hostname != "descargas.xunta.es":
        raise ValueError("Unexpected official link host in Xunta planning feed")
    date_text = dog.get_text(" ", strip=True).rsplit(" ", 1)[-1]
    day, month, year = date_text.split("/")
    publication = f"{year}-{month}-{day}"
    identifier = "viana-do-bolo-plan-" + hashlib.sha256(dog_url.encode()).hexdigest()[:16]
    return [{
        "id": identifier,
        "municipio": "Viana do Bolo",
        "codigo_ine": "32086",
        "titulo": "Plan básico municipal do Concello de Viana do Bolo (Ourense)",
        "tipo": "Plan Básico Municipal",
        "fase": "Información pública (DOG)",
        "fecha": None,
        "fecha_publicacion": publication,
        "url": source_url,
        "url_documento": dog_url,
        "url_documentacion": documents_url,
        "source": "xunta",
        "origen": "registro_informacion_publica_urbanistica",
        "descripcion": "Anuncio de información pública del Plan Básico Municipal. SIOTUGA identifica para Viana do Bolo o Plan Básico Autonómico y ausencia de planeamiento general.",
        "status_url": SIOTUGA_SOURCE,
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se publica geometría de expediente en estas fuentes.",
    }]


class VianaDoBoloAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://vianadobolo.sedelectronica.gal")

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public municipal licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_SOURCE, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=30) as response:
            if urlparse(response.geturl()).hostname != urlparse(PLANNING_SOURCE).hostname:
                raise ValueError("Unexpected redirect from Xunta planning feed")
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Xunta planning feed exceeds bounded response size")
            rows = parse_projects(body.decode(response.headers.get_content_charset() or "utf-8"), response.geturl())
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_SOURCE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
