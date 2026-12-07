"""Navalmanzano municipal planning record and Gestiona notice board."""
from __future__ import annotations

import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

TRANSPARENCY_URL = (
    "https://navalmanzano.sedelectronica.es/transparency/"
    "33cd0e39-901b-49db-a500-df8bf545b87d/"
)
PLANNING_DOCUMENT_URL = (
    "https://navalmanzano.sedelectronica.es/preview-document/"
    "6d6ee544-ff28-4f7f-bc07-4f93c32c9216"
)
BOARD_URL = "https://navalmanzano.sedelectronica.es/board/"


class _TransparencyLinks(HTMLParser):
    """Extract public, explicit links from the official transparency archive."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._href: str | None = None
        self._parts: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._parts = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join("".join(self._parts).split())))
            self._href = None


def parse_planning_inventory(source_html: str) -> list[dict[str, Any]]:
    """Return the explicitly listed municipal Normas Urbanísticas file."""
    parser = _TransparencyLinks()
    parser.feed(source_html)
    matches = [
        (href, label)
        for href, label in parser.links
        if "preview-document/6d6ee544-ff28-4f7f-bc07-4f93c32c9216" in href
        and "40141 R NUM DOCUMENTACION CONTENIDA" in label.upper()
    ]
    if len(matches) != 1:
        raise ValueError("Official transparency page no longer identifies the NUM record")
    _, title = matches[0]
    return [{
        "id": "navalmanzano-plan-num-40141",
        "municipio": "Navalmanzano",
        "codigo_ine": "40141",
        "titulo": "Normas Urbanísticas Municipales de Navalmanzano",
        "tipo": "Normas Urbanísticas Municipales",
        "fase": "aprobación inicial y exposición pública",
        "fecha": None,
        "fecha_publicacion": None,
        "descripcion": (
            "Expediente municipal de las Normas Urbanísticas Municipales y su "
            "Estudio Ambiental Estratégico. La documentación oficial refiere "
            "acuerdos plenarios de 2024-06-06, 2025-03-27 y 2025-06-19; "
            "no se asigna una fecha única de publicación a la ficha."
        ),
        "url": TRANSPARENCY_URL,
        "url_documento": PLANNING_DOCUMENT_URL,
        "documento_indice": title,
        "source": "ayuntamiento",
        "origen": "portal_transparencia_planeamiento",
        "publication_ready": False,
        "geometry_status": "No se ha verificado geometría parcelaria en esta fuente.",
    }]


class NavalmanzanoAyuntamientoAdapter(AyuntamientoAdapter):
    """Public Navalmanzano outputs; anuncios are delegated to Gestiona reader."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://navalmanzano.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(TRANSPARENCY_URL, headers={"User-Agent": "homes-municipio-navalmanzano/1.0"})
        with urlopen(request, timeout=30) as response:
            if response.geturl().split("?", 1)[0] != TRANSPARENCY_URL:
                raise ValueError("Unexpected redirect from official planning archive")
            content = response.read(2_000_001)
            if len(content) > 2_000_000:
                raise ValueError("Navalmanzano planning source exceeds response limit")
            rows = parse_planning_inventory(content.decode(response.headers.get_content_charset() or "utf-8"))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": TRANSPARENCY_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
