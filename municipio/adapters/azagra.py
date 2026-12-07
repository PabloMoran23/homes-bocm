"""Official Azagra notices (Gestiona) and the Navarra SIUN current plan."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SIUN_API = "https://administracionelectronica.navarra.es/SIUN_Consulta/api"
SIUN_PLAN_ID = 16973
SIUN_DETAIL_URL = f"{SIUN_API}/Instrumentos/{SIUN_PLAN_ID}"
SIUN_LIST_URL = f"{SIUN_API}/Instrumentos/PG/municipio/false"


class AzagraAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://azagra.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared Gestiona reader: all categories, all exposed pages."""
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            user_agent=str(self.config.get("user_agent", "homes-municipio-azagra/1.0")),
        )

    @staticmethod
    def parse_plan(detail: dict[str, Any]) -> list[dict[str, Any]]:
        if detail.get("idInstrumento") != SIUN_PLAN_ID:
            raise ValueError("SIUN detail is not the verified Azagra current plan")
        if detail.get("vigencia") is not True or detail.get("planGeneralVigente") is not True:
            raise ValueError("SIUN no longer marks the Azagra plan as current")
        if not any(
            agent.get("persona", {}).get("nombre") == "AYUNTAMIENTO AZAGRA"
            for agent in detail.get("instrumentosAgentes", [])
        ):
            raise ValueError("SIUN instrument is not attributed to Ayuntamiento de Azagra")

        docs = [
            {"titulo": d["denominacion"], "url": d["rutaFichero"]}
            for d in detail.get("instrumentosDocumentos", [])
            if d.get("rutaFichero", "").startswith(("https://administracionelectronica.navarra.es/", "https://gissiun.tracasa.es/"))
        ]
        if not docs:
            raise ValueError("SIUN plan no longer exposes official plan documents")
        approval = (detail.get("fechaDefinitiva") or "")[:10] or None
        return [{
            "id": "azagra-siun-plan-16973",
            "municipio": "Azagra",
            "codigo_ine": "31042",
            "titulo": detail.get("denominacion") or "Plan Municipal de Azagra",
            "tipo": "Plan Municipal",
            "fase": "aprobación definitiva",
            "fecha": approval,
            "fecha_aprob": approval,
            "fecha_publicacion": None,
            "url": SIUN_DETAIL_URL,
            "url_documento": next((d["url"] for d in docs if d["url"].lower().endswith(".pdf")), docs[0]["url"]),
            "documentos": docs,
            "source": "ayuntamiento",
            "origen": "SIUN_Gobierno_de_Navarra",
            "siun_id": SIUN_PLAN_ID,
            "num_expediente": detail.get("numExpediente"),
            "descripcion": detail.get("descripcion"),
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El SIUN enlaza cartografía en un visor; no se verificó geometría vectorial descargable.",
        }]

    def _fetch_json(self, url: str) -> Any:
        request = Request(url, headers={"User-Agent": str(self.config.get("user_agent", "homes-municipio-azagra/1.0")), "Accept": "application/json"})
        with urlopen(request, timeout=30) as response:
            payload = response.read(2_000_001)
        if len(payload) > 2_000_000:
            raise ValueError("SIUN response exceeded 2 MB")
        return json.loads(payload.decode("utf-8-sig"))

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # Current-plan index is a public official feed. Require its Azagra row
        # and a matching full detail before writing the snapshot.
        api = str(self.config.get("siun_api", SIUN_API)).rstrip("/")
        index = self._fetch_json(f"{api}/Instrumentos/PG/municipio/false")
        matches = [r for r in index if r.get("municipio", "").split(" <> ")[0].strip().upper() == "AZAGRA"]
        if len(matches) != 1 or matches[0].get("idInstrumento") != SIUN_PLAN_ID:
            raise ValueError("SIUN current-plan index no longer uniquely identifies Azagra instrument 16973")
        rows = self.parse_plan(self._fetch_json(f"{api}/Instrumentos/{SIUN_PLAN_ID}"))
        return {**self._write(out_jsonl, rows), "source": f"{api}/Instrumentos/PG/municipio/false", "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        result = self._write(out_jsonl, [])
        return {**result, "status": "disabled", "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
