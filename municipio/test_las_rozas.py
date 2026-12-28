"""Las Rozas lee el portal de transparencia oGov y reintenta la página de espera."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.las_rozas import (
    ENTITY_API,
    PGOU_URL,
    LasRozasAyuntamientoAdapter,
    is_wait_page,
    parse_entity_records,
)

WAIT_HTML = """<!DOCTYPE html>
<html lang="en"><head><title>One moment, please...</title></head>
<body>Please wait while your request is being verified...</body></html>
"""

PGOU_HTML = """
<html><head><title>Nuevo Plan General de Ordenación Urbana | Ayuntamiento de Las Rozas de Madrid</title></head>
<body>
<a href="/sites/NPGOU/DOCUMENTO URBANISTICO PRELIMINAR/01_DOCUMENTO.pdf">DUP</a>
<a href="https://www.lasrozas.es/sites/default/files/inline-files/AnverTurismo17.pdf">Anuncio</a>
</body></html>
"""

PARCIAL_PAYLOAD = {
    "data": [
        {
            "id": 1,
            "uuid": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
            "dynamic_entity_id": 141,
            "route": "/planes-parciales/Plan-Parcial-La-Granja",
            "data": {
                "inputDateComponent": "2026-03-30",
                "builderInputComponent1": {"es": "Plan Parcial de Reforma Interior UE XV-1 La Granja"},
                "documentUploadComponent": {
                    "image": "/download/BOCM-La-Granja.pdf",
                    "extension": "pdf",
                },
            },
        }
    ]
}


class LasRozasAdapterTests(unittest.TestCase):
    def _adapter(self) -> LasRozasAyuntamientoAdapter:
        return LasRozasAyuntamientoAdapter("las-rozas-de-madrid", {"request_delay_s": 0})

    def test_wait_page_is_detected(self):
        self.assertTrue(is_wait_page(WAIT_HTML))
        self.assertFalse(is_wait_page(PGOU_HTML))

    def test_pgou_title_prefers_document_name_over_year(self):
        rows = parse_entity_records(
            {
                "data": [
                    {
                        "id": 9,
                        "uuid": "pgou-1",
                        "dynamic_entity_id": 189,
                        "route": "/plan-general-de-ordenacion-urbanistica-pgou/Alegaciones-110-165",
                        "data": {
                            "inputDateComponent": "2021-05-19",
                            "builderInputComponent": {"es": "Alegaciones 110 165"},
                            "builderInputComponent1": {"es": "2021"},
                            "builderInputComponent2": {"es": "Normativa y Memorias PGOU"},
                            "documentUploadComponent": {
                                "image": "/download/ALEGACIONES_110_165.pdf",
                                "extension": "pdf",
                            },
                        },
                    }
                ]
            },
            entity_id=189,
            tipo="PGOU/NPGOU",
        )
        self.assertIn("Alegaciones 110 165", rows[0]["titulo"])
        self.assertNotEqual(rows[0]["titulo"], "2021")

    def test_parse_partial_plan_record(self):
        rows = parse_entity_records(PARCIAL_PAYLOAD, entity_id=141, tipo="plan parcial")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha"], "2026-03-30")
        self.assertIn("La Granja", rows[0]["titulo"])
        self.assertNotEqual(rows[0]["titulo"], "2026")
        self.assertEqual(rows[0]["pdf_url"], "https://transparencia.lasrozas.es/download/BOCM-La-Granja.pdf")
        self.assertEqual(rows[0]["origen"], "transparencia")

    def test_fetch_retries_wait_page(self):
        adapter = self._adapter()
        calls = {"n": 0}

        class FakeResp:
            def __init__(self, text: str):
                self.text = text

            def raise_for_status(self) -> None:
                return None

        def fake_get(url, timeout=60, headers=None):
            calls["n"] += 1
            if calls["n"] == 1:
                return FakeResp(WAIT_HTML)
            return FakeResp(PGOU_HTML)

        with patch.object(adapter.session, "get", side_effect=fake_get), patch(
            "municipio.adapters.las_rozas.time.sleep", return_value=None
        ):
            html = adapter._fetch(PGOU_URL)
        self.assertIn("01_DOCUMENTO.pdf", html)
        self.assertEqual(calls["n"], 2)

    def test_transparency_inventory_without_municipal_site(self):
        adapter = self._adapter()

        def fake_json(url: str):
            if "dynamic_entity_id=141" in url:
                return PARCIAL_PAYLOAD
            return {"data": []}

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch_json", side_effect=fake_json
        ), patch.object(adapter, "_collect_drupal_pgou", return_value=[]):
            out = Path(tmp) / "proyectos.jsonl"
            result = adapter.update_proyectos(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["rows"], 1)
        self.assertEqual(rows[0]["origen"], "transparencia")

    def test_empty_inventory_fails_closed(self):
        adapter = self._adapter()
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_collect_transparencia", return_value=[]
        ), patch.object(adapter, "_collect_drupal_pgou", return_value=[]):
            with self.assertRaisesRegex(ValueError, "No planning inventory"):
                adapter.update_proyectos(Path(tmp) / "proyectos.jsonl", Path(tmp) / "state.json")

    def test_wait_page_does_not_count_as_pgou_inventory(self):
        adapter = self._adapter()
        with patch.object(adapter, "_fetch", side_effect=ValueError("Municipal wait page")):
            self.assertEqual(adapter._collect_drupal_pgou(), [])

    def test_entity_api_url(self):
        self.assertIn("/api/v1/entity-record/index-all", ENTITY_API)


if __name__ == "__main__":
    unittest.main()
