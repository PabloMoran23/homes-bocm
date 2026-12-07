"""Ariza municipal planning documents; announcements use the shared Gestiona reader."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

URBANISMO_URL = "https://ariza.es/areas/urbanismo/"
PGOU_DRAWING = "https://ariza.es/wp-content/uploads/2021/10/O-1-PGOU-Ariza-Estructura-2016.pdf"


class _PlanLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        values = dict(attrs)
        href = values.get("href") or ""
        label = values.get("aria-label") or values.get("title") or ""
        self.links.append((href, label))

    def handle_data(self, data: str) -> None:
        if self.links:
            href, label = self.links[-1]
            if href.startswith("https://ariza.es/wp-content/uploads/"):
                self.links[-1] = (href, " ".join((label + " " + data).split()))


def parse_projects(page: str) -> list[dict[str, Any]]:
    """Return the published municipal PGOU only when the official page links it."""
    parser = _PlanLinks()
    parser.feed(page)
    found = {href for href, _ in parser.links if href == PGOU_DRAWING}
    if not found:
        raise ValueError("Ariza official urban planning page no longer links the PGOU drawing")
    return [{
        "id": "ariza-pgou-" + hashlib.sha256(PGOU_DRAWING.encode()).hexdigest()[:16],
        "municipio": "Ariza",
        "codigo_ine": "50034",
        "titulo": "Plan General de Ordenación Urbana de Ariza",
        "tipo": "PGOU",
        "fase": "planeamiento municipal publicado",
        "fecha": None,
        "fecha_publicacion": None,
        "fecha_acuerdo": None,
        "url": URBANISMO_URL,
        "url_documento": PGOU_DRAWING,
        "source": "ayuntamiento",
        "origen": "planeamiento_municipal",
        "descripcion": "Documento gráfico O-1 del PGOU enlazado desde el área municipal de Urbanismo.",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "El documento publicado no proporciona geometría extraída.",
    }]


class ArizaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://ariza.sedelectronica.es")

    def _projects(self) -> list[dict[str, Any]]:
        request = Request(
            self.config.get("urbanismo_url", URBANISMO_URL),
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-ariza/1.0")},
        )
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Ariza urban planning page exceeds bounded response size")
            page = body.decode(response.headers.get_content_charset() or "utf-8")
        return parse_projects(page)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._projects()
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": self.config.get("urbanismo_url", URBANISMO_URL)}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
