"""La Pobla de Farnals conserva Drupal e ICV si el tablón agota el timeout."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.la_pobla_de_farnals import (
    BOARD_URL,
    URBANISMO_URL,
    LaPoblaDeFarnalsAyuntamientoAdapter,
)
from municipio.http import PortalReadError

DRUPAL_HTML = """
<html><body>
<a href="/sites/www.lapobladefarnals.es/files/images/edicto_18-16_dripalia_0.pdf">edicto</a>
<p>Información pública DRIPALIA</p>
</body></html>
"""
BOARD_HTML = """
<table>
<tbody>
<tr>
<td class="class_name"><a href="https://lapobladefarnals.sedelectronica.es/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" title="Información pública del plan parcial">Anuncio</a></td>
<td class="class_folderCode">12/2026</td>
<td class="class_folderName">Planeamiento</td>
<td class="class_folderCategory">Urbanisme</td>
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
                "cod_ine_mun": "46139",
                "denominaci": "Plan general",
                "expediente": "20080556",
            },
            "geometry": None,
        }
    ]
}


class LaPoblaDeFarnalsAdapterTests(unittest.TestCase):
    def _adapter(self) -> LaPoblaDeFarnalsAyuntamientoAdapter:
        return LaPoblaDeFarnalsAyuntamientoAdapter(
            "la-pobla-de-farnals",
            {"request_delay_s": 0, "geometry": {"offsets": [0]}},
        )

    def test_board_timeout_keeps_drupal_and_icv(self):
        adapter = self._adapter()

        def fake_fetch(url: str, *, timeout: int = 60) -> str:
            if "sedelectronica.es/board" in url:
                raise TimeoutError(
                    f"{BOARD_URL}: timeout after 3 attempts (60s per attempt): "
                    "<urlopen error timed out>"
                )
            if url == URBANISMO_URL:
                return DRUPAL_HTML
            raise AssertionError(url)

        def fake_fetch_json(url: str, *, timeout: int = 90):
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
        self.assertGreaterEqual(result["rows"], 4)
        origenes = {row["origen"] for row in rows}
        self.assertIn("icv_wfs", origenes)
        self.assertIn("drupal_urbanismo", origenes)
        self.assertNotIn("tablon", origenes)
        self.assertTrue(any("dripalia" in (row.get("titulo") or "").lower() for row in rows))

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
            if url == URBANISMO_URL:
                return DRUPAL_HTML
            if "sedelectronica.es/board" in url:
                return BOARD_HTML
            raise AssertionError(url)

        with patch.object(adapter, "_fetch", side_effect=fake_fetch), patch.object(
            adapter,
            "_fetch_json",
            side_effect=TimeoutError("icv timeout after 3 attempts"),
        ):
            icv = adapter._collect_icv_proyectos()
            drupal = adapter._collect_drupal_urbanismo()
            board = adapter._collect_board()
        self.assertEqual(icv, [])
        self.assertGreaterEqual(len(drupal), 1)
        self.assertEqual(len(board), 1)


if __name__ == "__main__":
    unittest.main()
