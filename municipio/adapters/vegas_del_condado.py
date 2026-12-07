"""Vegas del Condado official planning sources and Gestiona notice board."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_PAGE = "https://www.aytovegasdelcondado.es/ayuntamiento/normas-urbanisticas/"
PLANNING_ARCHIVE = "http://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=201"
PUBLIC_PLANNING = "http://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?bInfoPublica=S&provincia=24&municipio=201"


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.href = ""
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href") or ""
            self.text = []

    def handle_data(self, data: str) -> None:
        if self.href:
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            self.links.append((" ".join("".join(self.text).split()), self.href))
            self.href, self.text = "", []


class VegasDelCondadoAyuntamientoAdapter(AyuntamientoAdapter):
    """Captures the public Gestiona board and the municipality's plan register."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))

    @staticmethod
    def parse_projects(page: str) -> list[dict[str, Any]]:
        parser = _Links()
        parser.feed(page)
        rows = []
        for title, href in parser.links:
            if not title:
                continue
            if title == "Documento PDF" or "Modificación Puntual" in title or "Aprobación Inicial Plan Especial" in title:
                url = urljoin(PLANNING_PAGE, href)
                rows.append({
                    "id": "vegas-del-condado-proy-" + hashlib.sha256(url.encode()).hexdigest()[:16],
                    "municipio": "Vegas del Condado", "codigo_ine": "24201",
                    "titulo": title, "tipo": "planeamiento_urbanistico",
                    "fecha": None, "fecha_publicacion": None, "url": PLANNING_PAGE,
                    "url_documento": url, "source": "ayuntamiento",
                    "origen": "normativa_urbanistica_municipal", "lat": None, "lon": None,
                    "geometry": None, "publication_ready": False,
                    "geometry_status": "No se ha verificado geometría de proyectos.",
                })
        if not rows:
            raise ValueError("La página municipal ya no expone documentos de planeamiento revisados")
        return rows

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_PAGE, headers={"User-Agent": "homes-municipio-vegas-del-condado/1.0"})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("La página de planeamiento excede el límite de lectura")
        rows = self.parse_projects(body.decode("utf-8", errors="replace"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_PAGE, "publication_ready": False}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
