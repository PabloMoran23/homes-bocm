"""Santa María de Guía conserva WordPress y SITCAN si la sede agota el timeout."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.santa_maria_de_guia import SantaMariaDeGuiaAyuntamientoAdapter
from municipio.http import PortalReadError

BOARD = "https://santamariadeguia.sedelectronica.es/board"
WP_PAGE = "https://santamariadeguia.es/area-de-desarrollo-urbanismo/"
PDF = "https://santamariadeguia.es/wp-content/uploads/2020/08/plano_peri_la_atalaya.pdf"
WP_HTML = (
    "<html><title>Área de desarrollo urbanismo</title>"
    f'<a href="{PDF}">plano peri la atalaya</a></html>'
)
SITCAN_JSON = {
    "result": {
        "resources": [
            {
                "name": "PGOU Santa María de Guía",
                "url": "https://opendata.sitcan.es/dataset/planeamiento-urbanistico-de-santa-maria-de-guia-de-gran-canaria",
            }
        ]
    }
}


class SantaMariaDeGuiaAdapterTests(unittest.TestCase):
    def test_board_timeout_keeps_wordpress_and_sitcan_rows(self):
        adapter = self._adapter()
        sede_timeout = TimeoutError(
            f"{BOARD}: timeout after 3 attempts (60s per attempt): <urlopen error timed out>"
        )

        def fake_fetch(url):
            if "sedelectronica.es" in url:
                raise sede_timeout
            if "package_show" in url:
                return json.dumps(SITCAN_JSON)
            if "geobdp" in url:
                return "<html></html>"
            return WP_HTML

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "proyectos.jsonl"
            state = Path(tmp) / "state.json"
            with patch.object(adapter, "_fetch", side_effect=fake_fetch):
                pages = adapter._collect_wp_pages()
                sitcan = adapter._collect_sitcan()
                result = adapter.update_proyectos(out, state)
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]

        self.assertTrue(any(row.get("origen") == "wordpress_pdf" for row in pages))
        self.assertEqual(len(sitcan), 1)
        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 2)
        origenes = {row.get("origen") for row in rows}
        self.assertIn("wordpress_pdf", origenes)
        self.assertIn("sitcan_ckan", origenes)
        self.assertTrue(any("plano_peri_la_atalaya" in str(row.get("titulo")) for row in rows))

    def test_board_portal_read_error_is_optional(self):
        adapter = self._adapter()
        with patch.object(
            adapter,
            "_fetch",
            side_effect=PortalReadError(f"{BOARD}: IncompleteRead after 3 attempts"),
        ):
            self.assertEqual(adapter._collect_wp_pages(), [])

    @staticmethod
    def _adapter() -> SantaMariaDeGuiaAyuntamientoAdapter:
        return SantaMariaDeGuiaAyuntamientoAdapter(
            "santa-maria-de-guia",
            {
                "request_delay_s": 0,
                "seed_pages": [WP_PAGE, BOARD],
            },
        )


if __name__ == "__main__":
    unittest.main()
