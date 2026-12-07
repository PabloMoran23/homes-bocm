"""Municipal Gestiona notice board reader for Casatejada."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse
from urllib.request import Request

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SITEX_RECORD = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37054"


class CasatejadaAyuntamientoAdapter(AyuntamientoAdapter):
    """Use the shared Gestiona reader for every public board category/page."""

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[Request], str] | None = None,
        sleep: Callable[[float], None] | None = None,
    ) -> BoardResult:
        kwargs: dict[str, Any] = {}
        if fetch is not None:
            kwargs["fetch"] = fetch
        if sleep is not None:
            kwargs["sleep"] = sleep
        return read_board(board_url, **kwargs)

    @staticmethod
    def parse_planning_record(page: str, url: str = SITEX_RECORD) -> list[dict[str, Any]]:
        """Parse the official SITEX PGM record; leave undocumented dates empty."""
        if urlparse(url).hostname != "sitex.juntaex.es" or not url.endswith("/37054"):
            raise ValueError("Unexpected SITEX record URL")
        soup = BeautifulSoup(page, "html.parser")
        if "Casatejada" not in soup.get_text(" ", strip=True):
            raise ValueError("SITEX record no longer identifies Casatejada")
        record = soup.select_one("[id='divplaneamiento37054']") or soup
        values: dict[str, str] = {}
        for row in record.select("tr"):
            cells = row.find_all(["th", "td"], recursive=False)
            if len(cells) >= 2:
                key = cells[0].get_text(" ", strip=True).rstrip(":")
                value = cells[1].get_text(" ", strip=True)
                if key and value:
                    values[key] = value
        title = "Plan General Municipal de Casatejada"
        if values.get("Ámbito territorial", "").casefold() != "casatejada":
            raise ValueError("SITEX record does not match the Casatejada municipality")
        status = values.get("Estado")
        if not status:
            raise ValueError("SITEX record has no status")
        return [{
            "id": "casatejada-sitex-37054",
            "municipio": "Casatejada",
            "codigo_ine": "10058",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fase": status,
            "descripcion": "Plan General Municipal. " + status + ".",
            "fecha": None,
            "fecha_publicacion": None,
            "url": url,
            "source": "ayuntamiento",
            "origen": "registro_planeamiento_SITEX",
            "registro_id": "37054",
            "publication_ready": False,
            "geometry_status": "No se ofrece geometría en esta ficha",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(SITEX_RECORD, timeout=30, headers={"User-Agent": "homes-municipio-casatejada/1.0"})
        response.raise_for_status()
        if response.url != SITEX_RECORD:
            raise ValueError("Unexpected SITEX redirect")
        rows = self.parse_planning_record(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SITEX_RECORD, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
