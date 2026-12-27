import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from municipio.adapters.malgrat_de_mar import (
    INE,
    SOURCE,
    MalgratDeMarAyuntamientoAdapter,
    parse_projects,
    parse_rpuc_planning,
)
from municipio.onboarding_snapshot import reviewed_records


def _payload(rows, totals=None):
    return {"totals": len(rows) if totals is None else totals, "llistat": rows}


MALGRAT_ROW = {
    "codi": "81110",
    "municipi": "Malgrat de Mar",
    "instrumentca": "Modificació pla ordenació urbanística municipal",
    "tema": "Modificació puntual del POUM Bon Pastor",
    "vigencia": "SI",
    "data": "2024-03-12 00:00:00.0",
    "nomComplet": "2023 / 001110 / B",
}

OTHER_ROW = {
    "codi": "252472",
    "municipi": "Barcelona",
    "instrumentca": "Pla territorial general",
    "tema": "Pla territorial metropolità de Barcelona",
    "vigencia": "SI",
    "data": "2010-05-12 00:00:00.0",
}


class MalgratTests(unittest.TestCase):
    def test_generic_consolidated_norms_are_not_projects(self):
        def item(title):return '<li class="article-item"><a href="'+SOURCE+'/a.html">'+title+'</a></li>'
        self.assertEqual(parse_projects(item('Text Consolidat de la Normativa')),[])
        row=parse_projects(item('Modificació puntual del POUM Bon Pastor'))[0]
        self.assertIsNone(row['fecha_aprob'])
        self.assertFalse(row['publication_ready'])

    def test_ine_is_malgrat_de_mar(self):
        self.assertEqual(INE, "08110")

    def test_rpuc_keeps_local_instruments_and_drops_other_towns(self):
        rows = parse_rpuc_planning(_payload([MALGRAT_ROW, OTHER_ROW]))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "malgrat-de-mar-rpuc-81110")
        self.assertEqual(rows[0]["codigo_ine"], "08110")
        self.assertEqual(rows[0]["fecha"], "2024-03-12")
        self.assertEqual(rows[0]["origen"], "planejament_municipal")
        kept = reviewed_records(Path("proyectos.jsonl"), rows)
        self.assertEqual(len(kept), 1)

    def test_incomplete_rpuc_page_fails_closed(self):
        with self.assertRaises(ValueError):
            parse_rpuc_planning(_payload([MALGRAT_ROW], totals=2))

    def test_unreachable_town_site_reads_rpuc(self):
        adapter = MalgratDeMarAyuntamientoAdapter("malgrat-de-mar", {})
        timeout = URLError("SSL: UNEXPECTED_EOF_WHILE_READING")
        with patch.object(adapter, "_municipal_rows", side_effect=timeout), patch.object(
            adapter, "_fetch_rpuc", return_value=_payload([MALGRAT_ROW, OTHER_ROW])
        ):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.update_proyectos(
                    Path(folder) / "proyectos.jsonl", Path(folder) / "state.json"
                )
                written = (Path(folder) / "proyectos.jsonl").read_text(encoding="utf-8")
        self.assertEqual(stats["rows"], 1)
        self.assertEqual(stats["fallback"], "municipal_tls")
        self.assertIn("malgrat-de-mar-rpuc-81110", written)
        self.assertNotIn("252472", written)

    def test_http_error_does_not_replace_the_municipal_inventory(self):
        adapter = MalgratDeMarAyuntamientoAdapter("malgrat-de-mar", {})
        forbidden = HTTPError(
            "https://www.ajmalgrat.cat", 403, "Forbidden", hdrs=None, fp=None
        )
        with patch.object(adapter, "_municipal_rows", side_effect=forbidden), patch.object(
            adapter, "_rpuc_rows", side_effect=AssertionError("fallback")
        ):
            with self.assertRaises(HTTPError):
                adapter.backfill_proyectos(Path("unused.jsonl"))

    def test_municipal_article_is_kept_when_the_town_site_responds(self):
        adapter = MalgratDeMarAyuntamientoAdapter("malgrat-de-mar", {})
        municipal = parse_projects(
            '<li class="article-item"><a href="'+SOURCE+'/a.html">Modificació puntual del POUM Bon Pastor</a></li>'
        )
        with patch.object(adapter, "_municipal_rows", return_value=municipal), patch.object(
            adapter, "_rpuc_rows", side_effect=AssertionError("fallback")
        ):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.backfill_proyectos(Path(folder) / "proyectos.jsonl")
                written = (Path(folder) / "proyectos.jsonl").read_text(encoding="utf-8")
        self.assertGreaterEqual(stats["rows"], 1)
        self.assertIn("Modificació puntual del POUM Bon Pastor", written)
        self.assertNotIn("fallback", stats)
        records = [json.loads(line) for line in written.splitlines() if line.strip()]
        self.assertTrue(all(row.get("origen") == "catalogo_planejament" for row in records))


if __name__ == "__main__":
    unittest.main()
