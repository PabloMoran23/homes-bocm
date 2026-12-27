"""Massamagrell conserva las páginas municipales e ICV si el tablón agota el timeout."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.massamagrell import (
    BOARD_URL,
    MassamagrellAyuntamientoAdapter,
)
from municipio.http import PortalReadError

BOARD_HTML = """
<table>
<tbody>
<tr>
<td class="class_name"><a href="https://massamagrell.sedelectronica.es/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" title="Información pública del plan parcial">Anuncio</a></td>
<td class="class_folderCode">12/2026</td>
<td class="class_folderName">Planeamiento</td>
<td class="class_boardCategory">Urbanismo</td>
<td class="class_description">Información pública</td>
<td class="class_dateFrom">01/09/2026</td>
</tr>
</tbody>
</table>
"""
ICV_JSON = {
    "features": [
        {
            "properties": {
                "cod_ine_mun": "46164",
                "denominaci": "Plan general",
                "expediente": "20080556",
            },
            "geometry": None,
        }
    ]
}


class MassamagrellAdapterTests(unittest.TestCase):
    def _adapter(self) -> MassamagrellAyuntamientoAdapter:
        return MassamagrellAyuntamientoAdapter(
            "massamagrell",
            {"request_delay_s": 0, "geometry": {"offsets": [0]}},
        )

    def test_board_timeout_keeps_seed_pages_and_icv(self):
        adapter = self._adapter()

        def fake_fetch(url: str, *, timeout: int = 60) -> str:
            if "sedelectronica.es/board" in url:
                raise TimeoutError(
                    f"{BOARD_URL}: timeout after 3 attempts (60s per attempt): "
                    "<urlopen error timed out>"
                )
            raise AssertionError(url)

        def fake_fetch_json(url: str, *, timeout: int = 90):
            if "InventarioSuSuz" in url:
                return {"features": []}
            if "terramapas.icv.gva.es" in url:
                return ICV_JSON
            raise AssertionError(url)

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch", side_effect=fake_fetch
        ), patch.object(adapter, "_fetch_json", side_effect=fake_fetch_json):
            out = Path(tmp) / "proyectos.jsonl"
            result = adapter.update_proyectos(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 7)
        origenes = {row["origen"] for row in rows}
        self.assertIn("icv_wfs", origenes)
        self.assertIn("web", origenes)
        self.assertNotIn("tablon", origenes)
        self.assertTrue(any("plan general" in (row.get("titulo") or "").lower() for row in rows))

    def test_board_portal_read_error_is_optional(self):
        adapter = self._adapter()
        with patch.object(
            adapter,
            "_fetch",
            side_effect=PortalReadError(f"{BOARD_URL}: IncompleteRead after 3 attempts"),
        ):
            self.assertEqual(adapter._collect_board(), [])

    def test_board_rows_still_collected_when_sede_responds(self):
        adapter = self._adapter()
        with patch.object(adapter, "_fetch", return_value=BOARD_HTML):
            rows = adapter._collect_board()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["expediente"], "12/2026")
        proyecto = adapter._board_to_proyecto(rows[0])
        self.assertIsNotNone(proyecto)
        self.assertEqual(proyecto["origen"], "tablon")

    def test_icv_timeout_does_not_abort_other_sources(self):
        adapter = self._adapter()

        def fake_fetch(url: str, *, timeout: int = 60) -> str:
            if "sedelectronica.es/board" in url:
                return BOARD_HTML
            raise AssertionError(url)

        with patch.object(adapter, "_fetch", side_effect=fake_fetch), patch.object(
            adapter,
            "_fetch_json",
            side_effect=TimeoutError("icv timeout after 3 attempts"),
        ):
            icv = adapter._collect_icv_proyectos()
            board = adapter._collect_board()
        self.assertEqual(icv, [])
        self.assertEqual(len(board), 1)

    def test_board_timeout_keeps_licencia_seed_pages(self):
        adapter = self._adapter()
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter,
            "_fetch",
            side_effect=TimeoutError(
                f"{BOARD_URL}: timeout after 3 attempts (60s per attempt): "
                "<urlopen error timed out>"
            ),
        ):
            out = Path(tmp) / "licencias.jsonl"
            result = adapter.update_licencias(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["rows"], 3)
        self.assertTrue(all(row.get("origen") != "tablon" for row in rows))


if __name__ == "__main__":
    unittest.main()
