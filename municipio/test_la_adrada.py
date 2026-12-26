"""La Adrada conserva WFS, PLAU y la web si el tablón agota el timeout."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.la_adrada import (
    LaAdradaAyuntamientoAdapter,
    PLAU_BASE,
    WP_BASE,
)
from municipio.http import PortalReadError

BOARD_URL = "https://adrada.sedelectronica.es/board"
PLAU_HTML = """
<table>
<tr>
<td>1</td>
<td>NUM</td>
<td>12/06/2025</td>
<td></td>
<td>Normas Urbanísticas Municipales</td>
<td><a href="#" onclick="doOpen('12345', 'NUM-ADRADA')">abrir</a></td>
</tr>
</table>
"""
WFS_JSON = {
    "features": [
        {
            "properties": {
                "n_titulo": "Sector SAU-1",
                "n_instrum": "PGOU",
                "c_id_sect": "05002-SAU1",
                "f_aprob": "2020-01-15",
            },
            "geometry": None,
        }
    ]
}
BOARD_HTML = """
<table>
<tbody>
<tr>
<td><a href="https://adrada.sedelectronica.es/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" title="Aprobación inicial del estudio de detalle">Anuncio</a></td>
<td>12/2026</td>
<td>Urbanismo</td>
<td>Urbanismo</td>
<td>Información pública</td>
<td>01/09/2026</td>
</tr>
</tbody>
</table>
"""


class LaAdradaAdapterTests(unittest.TestCase):
    def _adapter(self) -> LaAdradaAyuntamientoAdapter:
        return LaAdradaAyuntamientoAdapter(
            "la-adrada",
            {"request_delay_s": 0},
        )

    def test_board_timeout_keeps_wfs_plau_and_wp(self):
        adapter = self._adapter()

        def fake_fetch(url: str, *, sede: bool = False) -> str:
            if "sedelectronica.es/board" in url:
                raise TimeoutError(
                    f"{BOARD_URL}: timeout after 3 attempts (90s per attempt): "
                    "<urlopen error timed out>"
                )
            if "searchVPubDocMuniPlauPrint.do" in url:
                return PLAU_HTML
            raise AssertionError(url)

        def fake_fetch_json(url: str):
            if "idecyl.jcyl.es" in url:
                if "plau_cyl_instrumentos_ambito" in url:
                    return WFS_JSON
                return {"features": []}
            raise AssertionError(url)

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch", side_effect=fake_fetch
        ), patch.object(adapter, "_fetch_json", side_effect=fake_fetch_json):
            out = Path(tmp) / "proyectos.jsonl"
            result = adapter.update_proyectos(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 3)
        origenes = {row["origen"] for row in rows}
        self.assertIn("idecyl_wfs", origenes)
        self.assertIn("plau_jcyl", origenes)
        self.assertIn("wp_page", origenes)
        self.assertNotIn("tablon", origenes)
        self.assertTrue(any(row["url"].startswith(WP_BASE) for row in rows))
        self.assertTrue(any(PLAU_BASE in row["url"] for row in rows))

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

    def test_wfs_timeout_does_not_abort_other_sources(self):
        adapter = self._adapter()

        def fake_fetch(url: str, *, sede: bool = False) -> str:
            if "searchVPubDocMuniPlauPrint.do" in url:
                return PLAU_HTML
            if "sedelectronica.es/board" in url:
                return BOARD_HTML
            raise AssertionError(url)

        with patch.object(adapter, "_fetch", side_effect=fake_fetch), patch.object(
            adapter,
            "_fetch_json",
            side_effect=TimeoutError("idecyl timeout after 3 attempts"),
        ):
            rows = adapter._collect_wfs_proyectos()
            plau = adapter._collect_plau()
        self.assertEqual(rows, [])
        self.assertGreaterEqual(len(plau), 1)
        self.assertTrue(any(row["codigo"] == "NUM-ADRADA" for row in plau))


if __name__ == "__main__":
    unittest.main()
