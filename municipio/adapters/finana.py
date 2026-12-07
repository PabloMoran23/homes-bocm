"""Fiñana official notices: current Gestiona board and legacy DIPALME archive."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

LEGACY_BOARD = 'https://www.xn--fiana-pta.es/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?p=finana'
LEGACY_CURRENT = 'https://www.xn--fiana-pta.es/Servicios/cmsdipro/index.nsf/tablon_view_entidad_rol.xsp?p=finana'


class FinanaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=''):
        super().__init__(slug, config, base_url or 'https://sede.finana.es')

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {'status': 'disabled', 'rows': 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {'status': 'disabled', 'rows': 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {'status': 'disabled', 'rows': 0, 'reason': 'No verified public planning feed'}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use shared Gestiona pagination; preserve partial result if legacy archive blocks."""
        current = read_board(board_url, delay_s=0)
        # The former municipal site exposes both a current entity/role listing and
        # an archive listing. Keep both in scope; do not infer empty on denial.
        import requests
        for legacy_url in (LEGACY_CURRENT, LEGACY_BOARD):
            try:
                response = requests.get(legacy_url, timeout=25,
                                        headers={'User-Agent': 'homes-municipio-finana/1.0'})
                response.raise_for_status()
                if 'bobcmn' in response.text or 'pregunta es para probar' in response.text.lower():
                    raise RuntimeError('legacy municipal listing returned an automated-access challenge')
                # Fail closed until a verified page structure is available. The
                # endpoint is not considered empty merely because markup changed.
                raise RuntimeError('legacy municipal listing format is not verified')
            except Exception:
                current.truncated = True
        return current

