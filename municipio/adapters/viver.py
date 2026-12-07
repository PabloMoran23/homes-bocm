"""Fuentes oficiales de planeamiento municipal para Viver."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PGOU_PAGE = "https://viver.es/pgou/"
PGOU_FICHA = (
    "https://viver.es/archivos-grandes/PGOU-Viver/fichas/"
    "PGOU%20VIVER%202018%20-%20FICHAS%20DE%20PLANEAMIENTO%20Y%20GESTION_firmado.pdf"
)


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            label = " ".join("".join(self._text).split())
            self.links.append((label, self._href))
            self._href = None
            self._text = []


def parse_projects(page_html: str) -> list[dict[str, Any]]:
    """Return the one verified, definitive municipal planning instrument."""
    parser = _Links()
    parser.feed(page_html)
    # The official page visibly lists these fichas, but its current hyperlink
    # mistakenly points to the informative memory PDF. The separately exposed
    # official ficha PDF is validated by URL and PDF signature in backfill.
    listed = any("fichas de planeamiento" in label.lower() for label, _ in parser.links)
    if not listed:
        raise ValueError("El índice municipal ya no publica las fichas de planeamiento del PGOU")
    target = PGOU_FICHA
    identity = "viver|12140|pgou|2018|" + target
    return [{
        "id": "viver-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
        "municipio": "Viver",
        "codigo_ine": "12140",
        "titulo": "Plan General de Ordenación Urbana de Viver",
        "tipo": "PGOU",
        "fase": "aprobación definitiva",
        "fecha": None,
        "fecha_publicacion": None,
        "fecha_aprob": "2018-06-28",
        "url": PGOU_PAGE,
        "url_documento": target,
        "source": "ayuntamiento",
        "origen": "planeamiento_municipal",
        "descripcion": "Instrumento de planeamiento general municipal; fichas de planeamiento y gestión firmadas con aprobación definitiva de la CTU de Castellón el 28 de junio de 2018.",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "El feed municipal no ofrece geometría vectorial asociada al instrumento.",
    }]


class ViverAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or PGOU_PAGE)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PGOU_PAGE, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-viver/1.0")})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("El índice PGOU excede el límite de lectura")
            page = body.decode(response.headers.get_content_charset() or "utf-8")
            rows = parse_projects(page)
        # Confirm the direct official instrument is still available and is a PDF.
        with urlopen(Request(PGOU_FICHA, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-viver/1.0")}), timeout=30) as response:
            if not response.read(8).startswith(b"%PDF-"):
                raise ValueError("El documento oficial de fichas del PGOU ya no es un PDF")
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PGOU_PAGE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
