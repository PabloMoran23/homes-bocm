"""Higuera de las Dueñas conserva web, PLAU e IDECyL si el tablón agota el timeout."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.higuera_de_las_duenas import (
    HigueraDeLasDuenasAyuntamientoAdapter,
    SEDE_BASE,
    URBANISMO_INDEX,
)
from municipio.http import PortalReadError

BOARD_URL = f"{SEDE_BASE}/board"
BOARD_HTML = """
<table>
<tbody>
<tr>
<td>Anuncio</td>
<td>12/2026</td>
<td>Planeamiento</td>
<td>Urbanismo</td>
<td>Información pública de las normas urbanísticas</td>
<td>01/09/2026</td>
<td><a href="https://higueradelasduenas.sedelectronica.es/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" title="Información pública de las normas urbanísticas">Ver</a></td>
</tr>
</tbody>
</table>
"""
INDEX_HTML = """
<div class="fch" data-ids="mod-vi">
<a href="/ayuntamiento/normas-urbanisticas/modificacion-vi.html">
<h1>Modificación Puntual de las Normas Urbanísticas Municipales VI</h1>
<time datetime="2024-01-15">15/01/2024</time>
</div>
"""
DETAIL_HTML = '<div id="CON"><p>Aprobación definitiva de la modificación puntual.</p></main>'
WFS_JSON = {
    "features": [
        {
            "properties": {
                "n_titulo": "Normas urbanísticas",
                "c_id_sect": "nnss",
                "n_instrum": "NNSS",
            },
            "geometry": None,
        }
    ]
}


class HigueraDeLasDuenasAdapterTests(unittest.TestCase):
    def _adapter(self) -> HigueraDeLasDuenasAyuntamientoAdapter:
        return HigueraDeLasDuenasAyuntamientoAdapter(
            "higuera-de-las-duenas",
            {"request_delay_s": 0},
        )

    def _fake_fetch(self, url: str, timeout: int = 60) -> str:
        if "sedelectronica.es/board" in url or "sedelectronica.es/info" in url:
            raise TimeoutError(
                f"{BOARD_URL}: timeout after 3 attempts (45s per attempt): "
                "<urlopen error timed out>"
            )
        if "idecyl.jcyl.es" in url:
            return json.dumps(WFS_JSON)
        if url.rstrip("/") == URBANISMO_INDEX.rstrip("/"):
            return INDEX_HTML
        if "normas-urbanisticas" in url:
            return DETAIL_HTML
        raise AssertionError(url)

    def test_board_timeout_keeps_web_plau_and_wfs(self):
        adapter = self._adapter()
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch", side_effect=self._fake_fetch
        ):
            out = Path(tmp) / "proyectos.jsonl"
            result = adapter.update_proyectos(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 3)
        origenes = {row["origen"] for row in rows}
        self.assertIn("plau_jcyl", origenes)
        self.assertIn("web_normas_index", origenes)
        self.assertIn("idecyl_wfs", origenes)
        self.assertNotIn("tablon", origenes)
        self.assertTrue(any("normas urban" in (row.get("titulo") or "").lower() for row in rows))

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

        def fake_fetch(url: str, timeout: int = 60) -> str:
            if url.rstrip("/").endswith("/board"):
                return BOARD_HTML
            return "<html></html>"

        with patch.object(adapter, "_fetch", side_effect=fake_fetch):
            rows = adapter._collect_board()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["expediente"], "12/2026")
        proyecto = adapter._board_to_proyecto(rows[0])
        self.assertIsNotNone(proyecto)
        self.assertEqual(proyecto["origen"], "tablon")

    def test_wfs_timeout_does_not_abort_other_sources(self):
        adapter = self._adapter()

        def fake_fetch(url: str, timeout: int = 60) -> str:
            if "idecyl.jcyl.es" in url:
                raise TimeoutError("idecyl timeout after 3 attempts")
            if "sedelectronica.es/board" in url or "sedelectronica.es/info" in url:
                return BOARD_HTML
            if url.rstrip("/") == URBANISMO_INDEX.rstrip("/"):
                return INDEX_HTML
            if "normas-urbanisticas" in url:
                return DETAIL_HTML
            raise AssertionError(url)

        with patch.object(adapter, "_fetch", side_effect=fake_fetch):
            wfs = adapter._collect_wfs_proyectos()
            board = adapter._collect_board()
            index = adapter._parse_urbanismo_index()
        self.assertEqual(wfs, [])
        self.assertEqual(len(board), 1)
        self.assertEqual(len(index), 1)

    def test_board_timeout_keeps_licencia_seed_pages(self):
        adapter = self._adapter()
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter,
            "_fetch",
            side_effect=TimeoutError(
                f"{BOARD_URL}: timeout after 3 attempts (45s per attempt): "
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
