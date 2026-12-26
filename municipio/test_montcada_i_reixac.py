from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from municipio.adapters.montcada_i_reixac import (
    INE_MUN,
    MontcadaIReixacAyuntamientoAdapter,
    parse_rpuc_planning,
)


def _payload(rows, totals=None):
    return {"totals": len(rows) if totals is None else totals, "llistat": rows}


MONTCADA_ROW = {
    "codi": "128674",
    "municipi": "Montcada i Reixac",
    "instrumentca": "Modificació de pla general d'ordenació",
    "tema": "MPG ÀREA SÒL URBÀ MONTCADA CENTRE I POLÍGON INDUSTRIAL LA FERRERIA",
    "vigencia": "SI",
    "data": "1986-07-28 00:00:00.0",
    "nomComplet": "1986 / 003940 / M",
}

MOLLET_ROW = {
    "codi": "208037",
    "municipi": "Mollet del Vallès",
    "instrumentca": "Pla director urbanístic",
    "tema": "Pla director urbanístic de l'ACTUR Santa Maria de Gallecs",
    "vigencia": "SI",
    "data": "2005-05-23 00:00:00.0",
}


class MontcadaIReixacPlanningTests(unittest.TestCase):
    def test_ine_is_montcada_not_mollet(self):
        self.assertEqual(INE_MUN, "08125")

    def test_rpuc_keeps_montcada_instruments_and_drops_other_towns(self):
        rows = parse_rpuc_planning(_payload([MONTCADA_ROW, MOLLET_ROW]))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "montcada-i-reixac-rpuc-128674")
        self.assertEqual(rows[0]["codigo_ine"], "08125")
        self.assertEqual(rows[0]["fecha"], "1986-07-28")
        self.assertEqual(rows[0]["origen"], "planejament_municipal")
        self.assertFalse(rows[0]["publication_ready"])

    def test_incomplete_rpuc_page_fails_closed(self):
        with self.assertRaises(ValueError):
            parse_rpuc_planning(_payload([MONTCADA_ROW], totals=2))

    def test_unreachable_town_site_reads_rpuc(self):
        adapter = MontcadaIReixacAyuntamientoAdapter("montcada-i-reixac", {})
        timeout = URLError("SSL_ERROR_SYSCALL")
        with patch.object(adapter, "_fetch", side_effect=timeout), patch.object(
            adapter, "_fetch_rpuc", return_value=_payload([MONTCADA_ROW, MOLLET_ROW])
        ):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.update_proyectos(
                    Path(folder) / "proyectos.jsonl", Path(folder) / "state.json"
                )
                written = (Path(folder) / "proyectos.jsonl").read_text(encoding="utf-8")
        self.assertEqual(stats["rows"], 1)
        self.assertEqual(stats["fallback"], "municipal_tls")
        self.assertIn("montcada-i-reixac-rpuc-128674", written)
        self.assertNotIn("208037", written)

    def test_http_error_does_not_replace_the_municipal_inventory(self):
        adapter = MontcadaIReixacAyuntamientoAdapter("montcada-i-reixac", {})
        forbidden = HTTPError("https://www.montcada.cat", 403, "Forbidden", hdrs=None, fp=None)
        with patch.object(adapter, "_fetch", side_effect=forbidden), patch.object(
            adapter, "_rpuc_rows", side_effect=AssertionError("fallback")
        ):
            with self.assertRaises(HTTPError):
                adapter.backfill_proyectos(Path("unused.jsonl"))

    def test_municipal_project_page_is_kept_when_the_town_site_responds(self):
        adapter = MontcadaIReixacAyuntamientoAdapter(
            "montcada-i-reixac", {"request_delay_s": 0, "max_crawl_pages": 5}
        )
        listing = (
            '<a href="/ajuntament/planejament/projecte-de-reparcellacio-del-pau-santa-fe.html">'
            "Projecte de reparcel·lació</a>"
        )
        detail = "<h1>Projecte de reparcel·lació del PAU Santa Fe Exp. 3/2024/PU</h1>"

        def fake_fetch(url: str) -> str:
            if url.endswith("projecte-de-reparcellacio-del-pau-santa-fe.html"):
                return detail
            if url.endswith("/sitemap.xml"):
                return "<urlset></urlset>"
            return listing

        with patch.object(adapter, "_fetch", side_effect=fake_fetch), patch.object(
            adapter, "_rpuc_rows", side_effect=AssertionError("fallback")
        ):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.backfill_proyectos(Path(folder) / "proyectos.jsonl")
                written = (Path(folder) / "proyectos.jsonl").read_text(encoding="utf-8")
        self.assertGreaterEqual(stats["rows"], 1)
        self.assertIn("reparcellacio-del-pau-santa-fe", written)
        self.assertNotIn("fallback", stats)
        first = json.loads(written.splitlines()[0])
        self.assertEqual(first["municipio"], "Montcada i Reixac")


if __name__ == "__main__":
    unittest.main()
