"""Medina de Rioseco conserva WordPress, PLAI e IDECyL si la sede agota el timeout."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.medina_de_rioseco import MedinaDeRiosecoAyuntamientoAdapter
from municipio.http import PortalReadError

BOARD = "https://medinaderioseco.sedelectronica.es/board"
WP_PAGE = "https://medinaderioseco.org/urbanismo-y-vivienda/"
PDF = "https://medinaderioseco.org/download/pgou-medina-de-rioseco.pdf"
WP_HTML = (
    "<html><title>Urbanismo y Vivienda</title>"
    f'<a href="{PDF}">Plan General de Ordenacion Urbana</a></html>'
)
WP_PAGES = [
    {
        "title": {"rendered": "Plan General de Ordenacion Urbana"},
        "content": {"rendered": "<p>Aprobacion definitiva del PGOU</p>"},
        "link": "https://medinaderioseco.org/urbanismo-y-vivienda/plan-general-de-ordenacion-urbana/",
        "date": "2024-03-12T10:00:00",
    }
]
PLAI_HTML = """
<table>
<tr>
<td>1</td><td>PGOU</td><td>12/03/2024</td><td>Definitiva</td>
<td>Plan General de Ordenacion Urbana</td>
<td><a href="#" onclick="doOpen('12345')">doc</a></td>
</tr>
</table>
"""
WFS_JSON = {
    "features": [
        {
            "properties": {
                "n_titulo": "Sector SUR-D SR-06",
                "n_instrum": "PGOU",
                "c_id_sect": "47086-sr06",
                "n_num_sect": "SUR-D SR-06",
                "f_aprob": "2020-01-15",
            },
            "geometry": None,
        }
    ]
}


class MedinaDeRiosecoAdapterTests(unittest.TestCase):
    def test_board_timeout_keeps_wordpress_plai_and_wfs_rows(self):
        adapter = self._adapter()
        sede_timeout = TimeoutError(
            f"{BOARD}: timeout after 3 attempts (90s per attempt): <urlopen error timed out>"
        )

        def fake_fetch(url, *, sede=False):
            if "sedelectronica.es" in url:
                raise sede_timeout
            if "wp-json" in url:
                if "/pages?" in url:
                    return json.dumps(WP_PAGES)
                return json.dumps([])
            if "PlanPublica" in url:
                return PLAI_HTML
            if "geoserver" in url or "idecyl" in url:
                return json.dumps(WFS_JSON)
            return WP_HTML

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "proyectos.jsonl"
            state = Path(tmp) / "state.json"
            with patch.object(adapter, "_fetch", side_effect=fake_fetch):
                result = adapter.update_proyectos(out, state)
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 3)
        origenes = {row.get("origen") for row in rows}
        self.assertIn("wp_pages", origenes)
        self.assertIn("wp_pdf", origenes)
        self.assertIn("plai_jcyl", origenes)
        self.assertIn("idecyl_wfs", origenes)
        self.assertTrue(any("Plan General" in str(row.get("titulo")) for row in rows))

    def test_board_portal_read_error_is_optional(self):
        adapter = self._adapter()
        with patch.object(
            adapter,
            "_fetch",
            side_effect=PortalReadError(f"{BOARD}: IncompleteRead after 3 attempts"),
        ):
            self.assertEqual(adapter._collect_board(), [])

    @staticmethod
    def _adapter() -> MedinaDeRiosecoAyuntamientoAdapter:
        return MedinaDeRiosecoAyuntamientoAdapter(
            "medina-de-rioseco",
            {
                "request_delay_s": 0,
                "seed_pages": [WP_PAGE],
                "plai_max_pages": 1,
            },
        )


if __name__ == "__main__":
    unittest.main()
