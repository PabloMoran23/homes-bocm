"""Pantón, Lugo: shared Gestiona notice board and current planning record."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class PantonAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://concellodepanton.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the common esPublico/Gestiona pager without filtering categories."""
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            timeout=float(self.config.get("timeout") or 45),
        )

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # Snapshot of the verified Xunta environmental-assessment record. Its
        # public stable identifier is the expediente (not an invented project ID).
        source = (
            "https://medioambiente.xunta.gal/busca-por-palabra-clave?"
            "_aaeKeyword_WAR_aae__spage=%2Fportlet_action%2Faae%2FdetalleProxecto%3Fid%3D2821"
            "&_aaeKeyword_WAR_aae_id=2821&p_p_col_count=1&p_p_col_id=column-2"
            "&p_p_id=aaeKeyword_WAR_aae&p_p_lifecycle=0&p_p_mode=view&p_p_state=normal"
        )
        expediente = "2026AAE3065"
        documents = [
            "https://medioambiente.xunta.gal/busca-por-palabra-clave?p_p_id=aaeKeyword_WAR_aae&p_p_lifecycle=2&p_p_state=normal&p_p_mode=view&p_p_cacheability=cacheLevelPage&p_p_col_id=column-2&p_p_col_count=1&_aaeKeyword_WAR_aae_accion=descarga&_aaeKeyword_WAR_aae_idCodigo=14985&_aaeKeyword_WAR_aae_id=2821&_aaeKeyword_WAR_aae__spage=%2Fportlet_action%2Faae%2FdetalleProxecto%3Fid%3D2821",
            "https://medioambiente.xunta.gal/aaedescargas/documentos_AAE/2821/282114.zip",
            "https://medioambiente.xunta.gal/aaedescargas/documentos_AAE/2821/282116.zip",
            "https://medioambiente.xunta.gal/busca-por-palabra-clave?p_p_id=aaeKeyword_WAR_aae&p_p_lifecycle=2&p_p_state=normal&p_p_mode=view&p_p_cacheability=cacheLevelPage&p_p_col_id=column-2&p_p_col_count=1&_aaeKeyword_WAR_aae_accion=descarga&_aaeKeyword_WAR_aae_idCodigo=15160&_aaeKeyword_WAR_aae_id=2821&_aaeKeyword_WAR_aae__spage=%2Fportlet_action%2Faae%2FdetalleProxecto%3Fid%3D2821",
            "https://medioambiente.xunta.gal/busca-por-palabra-clave?p_p_id=aaeKeyword_WAR_aae&p_p_lifecycle=2&p_p_state=normal&p_p_mode=view&p_p_cacheability=cacheLevelPage&p_p_col_id=column-2&p_p_col_count=1&_aaeKeyword_WAR_aae_accion=descarga&_aaeKeyword_WAR_aae_idCodigo=15161&_aaeKeyword_WAR_aae_id=2821&_aaeKeyword_WAR_aae__spage=%2Fportlet_action%2Faae%2FdetalleProxecto%3Fid%3D2821",
        ]
        record = {
            "id": "panton-proy-" + hashlib.sha256(expediente.encode()).hexdigest()[:16],
            "municipio": "Pantón",
            "codigo_ine": "27041",
            "titulo": "Plan básico municipal do concello de Pantón",
            "tipo": "Outro planeamento urbanístico",
            "fase": "avaliación ambiental estratéxica rematada",
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_aprob": None,
            "fecha_consulta_inicio": "2026-01-20",
            "fecha_consulta_fin": "2026-03-03",
            "fecha_informe_ambiental": "2026-04-27",
            "fecha_publicacion_dog": "2026-05-13",
            "url": source,
            "url_documento": documents[0],
            "url_documentos": documents,
            "source": "Xunta de Galicia",
            "origen": "avaliacion_ambiental_estratexica",
            "expediente": expediente,
            "codigo_feed": "2821/2026",
            "descripcion": (
                "Expediente oficial AAE do Plan Básico Municipal. A consulta pública "
                "rematou o 03/03/2026 e a AAE consta como rematada; o plan continúa "
                "a súa tramitación e non se acredita aprobación urbanística definitiva."
            ),
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se ha verificado geometría oficial del plan",
        }
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": source, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

