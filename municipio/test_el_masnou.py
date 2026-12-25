from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from municipio.adapters.el_masnou import (
    INE_MUN,
    ElMasnouAyuntamientoAdapter,
    parse_rpuc_planning,
)


def _payload(rows, totals=None):
    return {"totals": len(rows) if totals is None else totals, "llistat": rows}


MASNOU_ROW = {
    "codi": "97069",
    "municipi": "El Masnou",
    "instrumentca": "Revisió pla general ordenació urbana municipal",
    "tema": "Revisió del Pla general d'ordenació",
    "vigencia": "SI",
    "data": "2012-05-14 00:00:00.0",
    "nomComplet": "2010 / 041000 / B",
}

OTHER_ROW = {
    "codi": "252472",
    "municipi": "Barcelona",
    "instrumentca": "Pla territorial general",
    "tema": "Pla territorial metropolità de Barcelona",
    "vigencia": "SI",
    "data": "2010-05-12 00:00:00.0",
}


class ElMasnouPlanningTests(unittest.TestCase):
    def test_ine_is_el_masnou_not_montcada(self):
        self.assertEqual(INE_MUN, "08118")

    def test_rpuc_keeps_masnou_instruments_and_drops_other_towns(self):
        rows = parse_rpuc_planning(_payload([MASNOU_ROW, OTHER_ROW]))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "el-masnou-rpuc-97069")
        self.assertEqual(rows[0]["codigo_ine"], "08118")
        self.assertEqual(rows[0]["fecha"], "2012-05-14")
        self.assertEqual(rows[0]["origen"], "planejament_municipal")
        self.assertFalse(rows[0]["publication_ready"])

    def test_incomplete_rpuc_page_fails_closed(self):
        with self.assertRaises(ValueError):
            parse_rpuc_planning(_payload([MASNOU_ROW], totals=2))

    def test_unreachable_town_site_reads_rpuc(self):
        adapter = ElMasnouAyuntamientoAdapter("el-masnou", {})
        timeout = URLError("SSL_ERROR_SYSCALL")
        with patch.object(adapter, "_fetch", side_effect=timeout), patch.object(
            adapter, "_fetch_rpuc", return_value=_payload([MASNOU_ROW, OTHER_ROW])
        ):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.update_proyectos(
                    Path(folder) / "proyectos.jsonl", Path(folder) / "state.json"
                )
                written = (Path(folder) / "proyectos.jsonl").read_text(encoding="utf-8")
        self.assertEqual(stats["rows"], 1)
        self.assertEqual(stats["fallback"], "municipal_tls")
        self.assertIn("el-masnou-rpuc-97069", written)
        self.assertNotIn("252472", written)

    def test_http_error_does_not_replace_the_municipal_inventory(self):
        adapter = ElMasnouAyuntamientoAdapter("el-masnou", {})
        forbidden = HTTPError("https://www.elmasnou.cat", 403, "Forbidden", hdrs=None, fp=None)
        with patch.object(adapter, "_fetch", side_effect=forbidden), patch.object(
            adapter, "_rpuc_rows", side_effect=AssertionError("fallback")
        ):
            with self.assertRaises(HTTPError):
                adapter.backfill_proyectos(Path("unused.jsonl"))

    def test_municipal_pdf_is_kept_when_the_town_site_responds(self):
        adapter = ElMasnouAyuntamientoAdapter("el-masnou", {"request_delay_s": 0})
        html = (
            '<a href="/media/repository/urbanisme/pgou/normativa_urbana.pdf">'
            "Normativa urbanística</a>"
        )
        with patch.object(adapter, "_fetch", return_value=html), patch.object(
            adapter, "_rpuc_rows", side_effect=AssertionError("fallback")
        ):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.backfill_proyectos(Path(folder) / "proyectos.jsonl")
                written = (Path(folder) / "proyectos.jsonl").read_text(encoding="utf-8")
        self.assertGreaterEqual(stats["rows"], 1)
        self.assertIn("normativa_urbana.pdf", written)
        self.assertNotIn("fallback", stats)


if __name__ == "__main__":
    unittest.main()
