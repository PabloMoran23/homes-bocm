"""Adapter for Sant Jaume d'Enveja's public Gestiona notice board."""
from __future__ import annotations

from pathlib import Path
from datetime import datetime
import hashlib
import json
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class SantJaumeEnvejaAyuntamientoAdapter(AyuntamientoAdapter):
    BOARD_URL = "https://santjaume.eadministracio.cat/board/"
    RPUC_API = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica"
    RPUC_SEARCH = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/cerca"
    MUNICIPALITY = "Sant Jaume d'Enveja"

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or self.BOARD_URL)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared Gestiona reader, which retains every listed category."""
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    @classmethod
    def fetch_planning_rows(cls) -> list[dict[str, Any]]:
        """Fetch all RPUC basic-search pages for the municipality, then select its records."""
        records: list[dict[str, Any]] = []
        first = 0
        total: int | None = None
        page_size = 100
        while total is None or first < total:
            query = urlencode({
                "municipi": "43902", "idioma": "ca", "firstRecord": first,
                "rpp": page_size, "sortDirection": "asc",
            })
            request = Request(
                f"{cls.RPUC_API}?{query}",
                headers={"User-Agent": "homes-municipio-sant-jaume-d-enveja/1.0", "Accept": "application/json"},
            )
            with urlopen(request, timeout=30) as response:
                payload = json.loads(response.read(2_000_001).decode("utf-8"))
            if not isinstance(payload, dict) or not isinstance(payload.get("llistat"), list):
                raise ValueError("RPUC response has an unexpected shape")
            page = payload["llistat"]
            reported = int(payload.get("totals", 0))
            total = reported if total is None else min(total, reported)
            if not page and first < total:
                raise ValueError("RPUC stopped before the reported final record")
            records.extend(
                row for row in page
                if isinstance(row, dict) and row.get("municipi") == cls.MUNICIPALITY
            )
            first += len(page)
            if len(page) < page_size:
                break
        return records

    @staticmethod
    def _project(row: dict[str, Any]) -> dict[str, Any]:
        identifier = str(row.get("codi") or "").strip()
        if not identifier:
            raise ValueError("RPUC record is missing its stable record code")
        raw_date = str(row.get("data") or "")
        date = None
        if raw_date:
            try:
                date = datetime.strptime(raw_date[:10], "%Y-%m-%d").date().isoformat()
            except ValueError:
                date = None
        url = f"https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/detallExpedient/{identifier}"
        return {
            "id": "sant-jaume-enveja-rpuc-" + hashlib.sha256(identifier.encode()).hexdigest()[:16],
            "municipio": "Sant Jaume d'Enveja", "codigo_ine": "43902",
            "titulo": str(row.get("tema") or row.get("instrumentca") or row.get("nomComplet") or "Planejament urbanístic"),
            "tipo": str(row.get("instrumentca") or "planejament_urbanistic").strip(),
            "fase": None, "fecha": date, "fecha_publicacion": date,
            "url": url, "url_documento": url, "source": "ayuntamiento",
            "origen": "registre_planejament_urbanistic_de_catalunya",
            "rpuc_id": identifier, "expediente": row.get("nomComplet"),
            "descripcion": str(row.get("tema") or "").strip(),
            "vigente": row.get("vigencia"), "registrado": row.get("registrat"),
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "RPUC exposes the planning record but no verified project geometry",
        }

    @staticmethod
    def _write_rows(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": "RPUC"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = [self._project(row) for row in self.fetch_planning_rows()]
        return self._write_rows(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
