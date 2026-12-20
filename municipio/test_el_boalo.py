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
