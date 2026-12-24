"""El Boalo sigue publicando la normativa tras caducar el certificado corporativo."""
from __future__ import annotations

import ssl
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.el_boalo import ElBoaloAyuntamientoAdapter
from municipio.manifest import load_yaml

NORMATIVA = "https://elboalo-cerceda-mataelpino.org/normativa-urbanistica/"
HTML = (
    '<a href="/wp-content/uploads/2011/07/Normas-Subsidiarias-BOCM.pdf">'
    "Normas Subsidiarias PGOU</a>"
)


class ElBoaloAdapterTests(unittest.TestCase):
    def test_manifest_reads_corporate_site_with_expired_certificate(self):
        raw = load_yaml(Path(__file__).parents[1] / "data/municipios/el-boalo/manifest.yaml")
        config = raw["portal"]["config"]
        self.assertTrue(config["insecure_ssl"])
        self.assertTrue(config["sede_insecure_ssl"])
        self.assertIn("2026-12-20", raw["portal"]["notes"])

    def test_corporate_fetch_skips_verification_only_when_configured(self):
        insecure = self._adapter(True)
        verified = self._adapter(False)
        with patch("municipio.adapters.el_boalo.urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = HTML.encode()
            rows = insecure._collect_seed_pdfs()
            insecure_ctx = urlopen.call_args.kwargs["context"]
            verified._collect_seed_pdfs()
            verified_ctx = urlopen.call_args.kwargs["context"]
        self.assertEqual(insecure_ctx.verify_mode, ssl.CERT_NONE)
        self.assertIsNone(verified_ctx)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["tipo"], "PGOU")
        self.assertTrue(rows[0]["pdf_url"].endswith("Normas-Subsidiarias-BOCM.pdf"))

    def test_tablon_timeout_keeps_wordpress_rows(self):
        adapter = self._adapter(True)
        posts = [
            {
                "title": {"rendered": "Aprobación inicial del PGOU"},
                "link": "https://elboalo-cerceda-mataelpino.org/pgou/",
                "date": "2026-12-01T10:00:00",
                "content": {"rendered": ""},
            }
        ]

        def fake_fetch(url, use_sede_ssl=False):
            if "sede.elboalo" in url:
                raise TimeoutError("The read operation timed out")
            if "wp-json" in url:
                return "[]"
            return HTML

        with patch.object(adapter, "_fetch", side_effect=fake_fetch), patch.object(
            adapter, "_fetch_json", return_value=posts
        ), patch.object(adapter, "_fetch_post") as fetch_post:
            collected = adapter._collect_seed_pdfs() + adapter._collect_wp_proyectos()
            tablon = adapter._collect_tablon()
        self.assertEqual(len(collected), 2)
        self.assertEqual(tablon, [])
        fetch_post.assert_not_called()
        self.assertTrue(any(row["pdf_url"].endswith("Normas-Subsidiarias-BOCM.pdf") for row in collected))
        self.assertTrue(any(row.get("origen") == "wp_posts" for row in collected))

    def test_tablon_post_timeout_stops_remaining_searches(self):
        adapter = self._adapter(True)
        adapter.search_terms = ("urbanismo", "licencia", "edicto")
        with patch.object(adapter, "_fetch", return_value="<html></html>"), patch.object(
            adapter, "_fetch_post", side_effect=TimeoutError("The read operation timed out")
        ) as fetch_post:
            rows = adapter._collect_tablon()
        self.assertEqual(rows, [])
        self.assertEqual(fetch_post.call_count, 1)

    @staticmethod
    def _adapter(insecure_ssl: bool) -> ElBoaloAyuntamientoAdapter:
        return ElBoaloAyuntamientoAdapter(
            "el-boalo",
            {
                "request_delay_s": 0,
                "insecure_ssl": insecure_ssl,
                "sede_insecure_ssl": True,
                "seed_pages": [NORMATIVA],
            },
        )


if __name__ == "__main__":
    unittest.main()
