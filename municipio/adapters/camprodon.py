"""Official Camprodon planning register and project feed."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://www.camprodon.cat/ajuntament/gestio-municipal/pla-general-urbanistic/"
RPUC_PREFIX = "https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/"
RPUC_ID = "267837"
RPUC_URL = f"{RPUC_PREFIX}{RPUC_ID}/documents"
MUNICIPALITY = "Camprodon"
INE = "17039"


class _PlanningLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._href: str | None = None
        self._text: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            title = " ".join("".join(self._text).split())
            self.links.append((self._href, title))
            self._href = None
            self._text = []


def parse_planning(html: str) -> list[dict[str, Any]]:
    """Return the current municipal PGOU dossier linked by the official site."""
    parsed = _PlanningLinks()
    parsed.feed(html)
    matches = [
        (href, title)
        for href, title in parsed.links
        if href.rstrip("/") == RPUC_URL.rstrip("/")
        and RPUC_ID in href
        and title
    ]
    if not matches:
        raise ValueError("Camprodon municipal planning page no longer links RPUC dossier 267837")
    href, title = matches[0]
    if href != RPUC_URL:
        raise ValueError("Unexpected RPUC URL for Camprodon planning dossier")
    record_id = "camprodon-plan-" + hashlib.sha256(href.encode("utf-8")).hexdigest()[:16]
    return [{
        "id": record_id,
        "municipio": MUNICIPALITY,
        "codigo_ine": INE,
        "titulo": title,
        "tipo": "PGOU vigente",
        "fase": None,
        "fecha": None,
        "url": PLANNING_URL,
        "url_documento": RPUC_URL,
        "source": "ayuntamiento",
        "origen": "planejament_municipal",
        "rpuc_id": RPUC_ID,
        "descripcion": "Planejament general vigent publicat pel municipi i consultable al Registre de Planejament Urbanístic de Catalunya.",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se ha verificado geometría del expediente en el visor RPUC.",
    }]


class CamprodonAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or PLANNING_URL)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(
            PLANNING_URL,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-camprodon/1.0")},
        )
        with urlopen(request, timeout=30) as response:
            if response.geturl().split("/", 3)[:3] != PLANNING_URL.split("/", 3)[:3]:
                raise ValueError("Unexpected redirect while reading Camprodon planning source")
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Camprodon planning source exceeds bounded response size")
            rows = parse_planning(body.decode(response.headers.get_content_charset() or "utf-8"))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public register of granted licences"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

