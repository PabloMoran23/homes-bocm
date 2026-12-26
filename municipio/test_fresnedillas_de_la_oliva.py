"""Fresnedillas de la Oliva conserva WordPress y SITCM si la sede agota el timeout."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.fresnedillas_de_la_oliva import (
    URBANISMO_CITIZEN_URL,
    WP_BASE,
    FresnedillasDeLaOlivaAyuntamientoAdapter,
)
from municipio.http import PortalReadError

WP_PAGES = [
    {
        "id": 1,
        "link": f"{WP_BASE}/pleno-urbanismo/",
        "title": {"rendered": "Pleno: aprobación del plan parcial SAU Peña Gorda"},
        "content": {
            "rendered": "<p>Aprobación inicial del plan parcial de urbanismo SAU Peña Gorda.</p>"
        },
        "date": "2024-03-12T10:00:00",
    }
]
WFS_JSON = {
    "features": [
        {
            "properties": {
                "DS_NOMB_AMB": "UA-1",
                "DS_FIG_DES": "Unidad de actuación",
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[-4.17, 40.48], [-4.16, 40.48], [-4.16, 40.49], [-4.17, 40.48]]],
            },
        }
    ]
}
BOARD_HTML = """
<table>
<tbody>
<tr>
<td class="class_name" data-label="Documento">Anuncio</td>
<td class="class_folderCode" data-label="Expediente">12/2026</td>
<td class="class_folderName" data-label="Procedimiento">Planeamiento</td>
<td class="class_boardCategory" data-label="Categoría">Urbanismo</td>
<td class="class_description" data-label="Descripción">Información pública de las normas subsidiarias</td>
<td class="class_dateFrom" data-label="Fecha">01/09/2026</td>
<td><a href="https://fresnedillasdelaoliva.sedelectronica.es/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee">Ver</a></td>
</tr>
</tbody>
</table>
"""


class FresnedillasDeLaOlivaAdapterTests(unittest.TestCase):
    def _adapter(self) -> FresnedillasDeLaOlivaAyuntamientoAdapter:
        return FresnedillasDeLaOlivaAyuntamientoAdapter(
            "fresnedillas-de-la-oliva",
            {"request_delay_s": 0},
        )

    def _timeout(self, url: str) -> TimeoutError:
        return TimeoutError(
            f"{url}: timeout after 3 attempts (60s per attempt): <urlopen error timed out>"
        )

    def _fake_fetch(self, url: str) -> str:
        if "sedelectronica.es" in url:
            raise self._timeout(url)
        if "wp-json/wp/v2/pages" in url:
            return json.dumps(WP_PAGES)
        if "idem.comunidad.madrid" in url:
            return json.dumps(WFS_JSON)
        if "fresnedillasdelaoliva.es" in url:
            return "<html><body><h1>Ayuntamiento</h1></body></html>"
        raise AssertionError(url)

    def test_citizen_service_timeout_keeps_wp_and_wfs(self):
        adapter = self._adapter()
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch", side_effect=self._fake_fetch
        ):
            out = Path(tmp) / "proyectos.jsonl"
            result = adapter.update_proyectos(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 2)
        origenes = {row["origen"] for row in rows}
        self.assertIn("wp_pleno", origenes)
        self.assertIn("sit_wfs", origenes)
        self.assertNotIn("sede_board", origenes)
        self.assertTrue(any("SAU Peña Gorda" in (row.get("titulo") or "") for row in rows))

    def test_citizen_service_portal_read_error_is_optional(self):
        adapter = self._adapter()
        with patch.object(
            adapter,
            "_fetch",
            side_effect=PortalReadError(
                f"{URBANISMO_CITIZEN_URL}: IncompleteRead after 3 attempts"
            ),
        ):
            self.assertEqual(adapter._collect_wp(), [])
            tramites = adapter._collect_licencia_info_pages()
        self.assertEqual(len(tramites), 3)
        self.assertTrue(all(row.get("origen") in ("sede_tramite", "sede_tablon") for row in tramites))

    def test_board_rows_still_collected_when_sede_responds(self):
        adapter = self._adapter()

        def fake_fetch(url: str) -> str:
            if url.rstrip("/").endswith("/board"):
                return BOARD_HTML
            return "<html></html>"

        with patch.object(adapter, "_fetch", side_effect=fake_fetch):
            rows = adapter._collect_board()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["expediente"], "12/2026")
        proyecto = adapter._board_to_proyecto(rows[0])
        self.assertIsNotNone(proyecto)
        self.assertEqual(proyecto["origen"], "sede_board")

    def test_wfs_timeout_does_not_abort_other_sources(self):
        adapter = self._adapter()

        def fake_fetch(url: str) -> str:
            if "idem.comunidad.madrid" in url:
                raise self._timeout(url)
            if "sedelectronica.es/board" in url:
                return BOARD_HTML
            if "wp-json/wp/v2/pages" in url:
                return json.dumps(WP_PAGES)
            if "sedelectronica.es" in url:
                return "<html></html>"
            if "fresnedillasdelaoliva.es" in url:
                return "<html><body><h1>Ayuntamiento</h1></body></html>"
            raise AssertionError(url)

        with patch.object(adapter, "_fetch", side_effect=fake_fetch):
            wfs = adapter._collect_sit_ambitos()
            board = adapter._collect_board()
            wp = adapter._collect_wp()
        self.assertEqual(wfs, [])
        self.assertEqual(len(board), 1)
        self.assertTrue(any(row.get("origen") == "wp_pleno" for row in wp))

    def test_sede_timeout_keeps_licencia_seed_pages(self):
        adapter = self._adapter()
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter,
            "_fetch",
            side_effect=self._timeout(URBANISMO_CITIZEN_URL),
        ):
            out = Path(tmp) / "licencias.jsonl"
            result = adapter.update_licencias(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["rows"], 3)
        self.assertTrue(all(row.get("origen") != "sede_board" for row in rows))


if __name__ == "__main__":
    unittest.main()
