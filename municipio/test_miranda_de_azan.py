"""Miranda de Azán conserva Jimdo e IDECyL si la sede agota el timeout."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.miranda_de_azan import MirandaDeAzanAyuntamientoAdapter
from municipio.http import PortalReadError

BOARD = "https://mirandadeazan.sedelectronica.es/board"
JIMDO = "https://www.mirandadeazan.com/areas/urbanismo/normas-urban%C3%ADsticas/"
PDF_HREF = "/app/download/123/Normas+Urbanisticas+Miranda.pdf"
JIMDO_HTML = f'<html><title>Normas urbanísticas</title><a href="{PDF_HREF}">NS</a></html>'
WFS_JSON = {
    "features": [
        {
            "properties": {
                "n_titulo": "NORMAS URBANÍSTICAS MUNICIPALES",
                "c_plan": "37192NUM",
                "n_instrum": "NUM",
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[-5.68, 40.88], [-5.67, 40.88], [-5.67, 40.89], [-5.68, 40.88]]],
            },
        }
    ]
}


class MirandaDeAzanAdapterTests(unittest.TestCase):
    def test_board_timeout_keeps_jimdo_and_wfs_rows(self):
        adapter = self._adapter()
        sede_timeout = TimeoutError(
            f"{BOARD}: timeout after 3 attempts (60s per attempt): <urlopen error timed out>"
        )

        def fake_fetch(url, *, sede=False, timeout=60):
            if sede or "sedelectronica.es" in url:
                raise sede_timeout
            if "geoserver" in url:
                return json.dumps(WFS_JSON)
            return JIMDO_HTML

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "proyectos.jsonl"
            state = Path(tmp) / "state.json"
            with patch.object(adapter, "_fetch", side_effect=fake_fetch):
                board = adapter._collect_board()
                tramites = adapter._collect_tramites()
                result = adapter.update_proyectos(out, state)
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]

        self.assertEqual(board, [])
        self.assertEqual(tramites, [])
        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 2)
        origenes = {row.get("origen") for row in rows}
        self.assertIn("jimdo_pdf", origenes)
        self.assertIn("idecyl_wfs", origenes)
        self.assertTrue(any("Normas Urbanisticas Miranda" in str(row.get("titulo")) for row in rows))

    def test_board_portal_read_error_is_optional(self):
        adapter = self._adapter()
        with patch.object(
            adapter,
            "_fetch",
            side_effect=PortalReadError(f"{BOARD}: IncompleteRead after 3 attempts"),
        ):
            self.assertEqual(adapter._collect_board(), [])

    @staticmethod
    def _adapter() -> MirandaDeAzanAyuntamientoAdapter:
        return MirandaDeAzanAyuntamientoAdapter(
            "miranda-de-azan",
            {
                "request_delay_s": 0,
                "insecure_ssl": True,
                "seed_pages": [JIMDO],
            },
        )


if __name__ == "__main__":
    unittest.main()
