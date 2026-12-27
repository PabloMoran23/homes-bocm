"""La Llosa de Ranes conserva Drupal e ICV si la sede agota el timeout."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.la_llosa_de_ranes import LaLlosaDeRanesAyuntamientoAdapter
from municipio.http import PortalReadError

BOARD = "https://lallosaderanes.sedelectronica.es/board/"
SEED = "https://www.lallosaderanes.es/pagina/urbanisme"
PDF = "https://www.lallosaderanes.es/sites/www.lallosaderanes.es/files/pgou-llosa.pdf"
SEED_HTML = (
    "<html><h1>Urbanisme</h1>"
    f'<a href="/sites/www.lallosaderanes.es/files/pgou-llosa.pdf">PGOU</a></html>'
)
WFS_GML = """<?xml version="1.0"?>
<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs/2.0"
                       xmlns:gml="http://www.opengis.net/gml"
                       xmlns:ms="http://mapserver.gis.umn.edu/mapserver">
  <wfs:member>
    <ms:InventarioSuSuz>
      <ms:cod_ine_mun>46157</ms:cod_ine_mun>
      <ms:id>ambito-1</ms:id>
      <ms:pp>Sector 1</ms:pp>
      <ms:ue></ms:ue>
      <ms:clasificacion>SUZ</ms:clasificacion>
      <ms:f_aprob>2018-05-01</ms:f_aprob>
    </ms:InventarioSuSuz>
  </wfs:member>
</wfs:FeatureCollection>
"""


class LaLlosaDeRanesAdapterTests(unittest.TestCase):
    def test_board_timeout_keeps_drupal_and_wfs_rows(self):
        adapter = self._adapter()
        sede_timeout = TimeoutError(
            f"{BOARD}: timeout after 3 attempts (60s per attempt): <urlopen error timed out>"
        )

        def fake_fetch(url, *, timeout=60):
            if "sedelectronica.es" in url:
                raise sede_timeout
            return SEED_HTML

        def fake_bytes(url, *, timeout=120):
            return WFS_GML.encode()

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "proyectos.jsonl"
            state = Path(tmp) / "state.json"
            with (
                patch.object(adapter, "_fetch", side_effect=fake_fetch),
                patch.object(adapter, "_fetch_bytes", side_effect=fake_bytes),
            ):
                result = adapter.update_proyectos(out, state)
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 2)
        origenes = {row.get("origen") for row in rows}
        self.assertIn("icv_wfs", origenes)
        self.assertTrue(origenes & {"drupal_pagina", "drupal_pdf"})
        self.assertTrue(any("Urbanisme" in str(row.get("titulo")) or "pgou" in str(row.get("titulo")).lower() for row in rows))
        self.assertTrue(any(PDF in str(row.get("url")) or "Sector 1" in str(row.get("titulo")) for row in rows))

    def test_board_portal_read_error_is_optional(self):
        adapter = self._adapter()
        with patch.object(
            adapter,
            "_fetch",
            side_effect=PortalReadError(f"{BOARD}: IncompleteRead after 3 attempts"),
        ):
            self.assertEqual(adapter._collect_board(), [])

    @staticmethod
    def _adapter() -> LaLlosaDeRanesAyuntamientoAdapter:
        return LaLlosaDeRanesAyuntamientoAdapter(
            "la-llosa-de-ranes",
            {
                "request_delay_s": 0,
                "seed_pages": [SEED],
            },
        )


if __name__ == "__main__":
    unittest.main()
