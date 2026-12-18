"""Offline checks for the Coslada inventory paths and document grid."""

import ssl
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.coslada import (
    DEFAULT_PROYECTO_PAGES,
    _SECTIGO_CA,
    CosladaAyuntamientoAdapter,
    ssl_context,
)

PAGE = "https://coslada.es/politica-territorial/urbanismo/convenios-urbanisticos/"
HTML = """
<div class='document-icon-row'>
   <div class="document-icon">
      <a href="https://coslada.es/politica-territorial/wp-content/uploads/sites/6/2024/03/Convenio-Drenaje.pdf">
         <span class="title">Convenio Drenaje Terrenos Estacion Hospital Henares</span>
      </a>
   </div>
</div>
"""


class CosladaTests(unittest.TestCase):
    def test_inventory_follows_the_live_slugs(self):
        adapter = CosladaAyuntamientoAdapter("coslada")
        self.assertEqual(adapter.fetch_base, "https://coslada.es")
        self.assertIn("planeaminentos", " ".join(DEFAULT_PROYECTO_PAGES))
        self.assertIn("/urbanismo/pgou/", " ".join(adapter.proyecto_pages))
        self.assertNotIn("planes-planeamiento", " ".join(adapter.proyecto_pages))
        self.assertNotIn("toools.es", adapter.fetch_base)

    def test_sectigo_intermediate_stays_rooted(self):
        self.assertTrue(_SECTIGO_CA.is_file())
        self.assertTrue(_SECTIGO_CA.read_text().startswith("-----BEGIN CERTIFICATE-----"))
        context = ssl_context()
        if hasattr(ssl, "VERIFY_X509_PARTIAL_CHAIN"):
            self.assertFalse(context.verify_flags & ssl.VERIFY_X509_PARTIAL_CHAIN)

    def test_document_grid_becomes_a_proyecto(self):
        adapter = CosladaAyuntamientoAdapter("coslada", config={"request_delay_s": 0})
        with patch.object(adapter, "_fetch", return_value=HTML):
            rows = adapter._collect_proyectos()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["tipo"], "convenio urbanístico")
        self.assertTrue(rows[0]["pdf_url"].endswith("Convenio-Drenaje.pdf"))

    def test_update_writes_rows(self):
        adapter = CosladaAyuntamientoAdapter("coslada", config={"request_delay_s": 0})
        with tempfile.TemporaryDirectory() as tmp, patch.object(adapter, "_fetch", return_value=HTML):
            out = Path(tmp) / "proyectos.jsonl"
            state = Path(tmp) / "state.json"
            result = adapter.update_proyectos(out, state)
        self.assertEqual(result["rows"], 1)
        self.assertEqual(result["status"], "ok")
