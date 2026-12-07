"""Valleseco official municipal notices and planning sources."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARDS = (
    "https://valleseco.sedelectronica.es/board/",
    "https://somdevalle.sedelectronica.es/board/",
)
PLANNING_ARCHIVE = (
    "https://www3.gobiernodecanarias.org/aplicaciones/archivoplaneamientopt/"
    "pages/consulta/islaMunicipio.jsp?municipio=32&provincia=35"
)


class VallesecoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://valleseco.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union of the town hall and its municipal development company's boards."""
        urls = (board_url, *(url for url in BOARDS if url != board_url))
        records: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        errors: list[str] = []
        for url in urls:
            try:
                result = read_board(
                    url,
                    delay_s=float(self.config.get("request_delay_s") or 0.4),
                    insecure_ssl=self.config.get("insecure_ssl") is True,
                )
                clicks += result.clicks
                truncated = truncated or result.truncated
                for record in result.anuncios:
                    records.setdefault(record["id"], record)
            except Exception as exc:  # retain accessible board records, expose the gap
                errors.append(f"{url}: {type(exc).__name__}: {exc}")
                truncated = True
        if errors and not records:
            raise RuntimeError("; ".join(errors))
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # Official Canary Islands planning archive lists four general instruments.
        # The currently operative municipal baseline is documented by the archive
        # and municipal source, but the archive's legacy UI exposes no project geometry.
        source = "https://www3.gobiernodecanarias.org/aplicaciones/archivoplaneamientopt/pages/consulta/islaMunicipio.jsp?municipio=32&provincia=35"
        identity = "nnss-valleseco-1995"
        rows = [{
            "id": "valleseco-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
            "municipio": "Valleseco", "codigo_ine": "35032",
            "titulo": "Normas Subsidiarias de Planeamiento de Valleseco",
            "tipo": "planeamiento_urbanistico", "fase": "vigente",
            "fecha": None, "fecha_publicacion": "1995-05-29", "fecha_aprob": None,
            "url": source, "url_documento": "https://www.idecanarias.es/resources/PLA_ENP_URB/URB_PLA/GC/Vall/446/indice.html",
            "source": "ayuntamiento", "origen": "archivo_oficial_planeamiento_canarias",
            "descripcion": "Instrumento vigente según el Archivo de Planeamiento del Gobierno de Canarias.",
            "lat": None, "lon": None, "geometry": None, "publication_ready": False,
            "geometry_status": "El archivo de planeamiento no ofrece geometría consultable en el registro municipal.",
        }]
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
