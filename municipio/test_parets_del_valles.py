from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import requests

from municipio.adapters.parets_del_valles import (
    INE_MUN,
    SETTINGS,
    ParetsDelVallesAyuntamientoAdapter,
    parse_inventory,
    parse_rpuc_planning,
)
from municipio.onboarding_snapshot import reviewed_records


def _payload(rows, totals=None):
    return {"totals": len(rows) if totals is None else totals, "llistat": rows}


PARETS_ROW = {
    "codi": "85766",
    "municipi": "Parets del Vallès",
    "instrumentca": "Pla d'ordenacio urbanistica municipal",
    "tema": "Revisio del Pla general d'ordenacio",
    "vigencia": "SI",
    "data": "2007-06-01 00:00:00.0",
    "nomComplet": "2007 / 026543 / B",
}

OTHER_ROW = {
    "codi": "252472",
    "municipi": "Barcelona",
    "instrumentca": "Pla territorial general",
    "tema": "Pla territorial metropolita de Barcelona",
    "vigencia": "SI",
    "data": "2010-05-12 00:00:00.0",
}

INVENTORY_HTML = (
    '<div class="ddbbtext"><h3>Pla especial Can Serra</h3>'
    '<a href="/media/repository/document.pdf">Normativa</a></div>'
)


class ParetsPlanningTests(unittest.TestCase):
    def test_ine_is_parets(self):
        self.assertEqual(INE_MUN, "08159")

    def test_rpuc_keeps_local_instruments_and_drops_other_towns(self):
        rows = parse_rpuc_planning(_payload([PARETS_ROW, OTHER_ROW]))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "parets-del-valles-rpuc-85766")
        self.assertEqual(rows[0]["codigo_ine"], "08159")
        self.assertEqual(rows[0]["fecha"], "2007-06-01")
        self.assertEqual(rows[0]["origen"], "planejament_municipal")
        kept = reviewed_records(Path("proyectos.jsonl"), rows)
        self.assertEqual(len(kept), 1)

    def test_incomplete_rpuc_page_fails_closed(self):
        with self.assertRaises(ValueError):
            parse_rpuc_planning(_payload([PARETS_ROW], totals=2))

    def test_unreachable_town_site_reads_rpuc(self):
        adapter = ParetsDelVallesAyuntamientoAdapter("parets-del-valles")
        timeout = requests.exceptions.SSLError("UNEXPECTED_EOF_WHILE_READING")
        with patch.object(adapter, "_fetch_municipal", side_effect=timeout), patch.object(
            adapter, "_fetch_rpuc", return_value=_payload([PARETS_ROW, OTHER_ROW])
        ):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.update_proyectos(
                    Path(folder) / "proyectos.jsonl", Path(folder) / "state.json"
                )
                written = (Path(folder) / "proyectos.jsonl").read_text(encoding="utf-8")
        self.assertEqual(stats["rows"], 1)
        self.assertEqual(stats["fallback"], "municipal_tls")
        self.assertIn("parets-del-valles-rpuc-85766", written)
        self.assertNotIn("252472", written)

    def test_http_error_does_not_replace_the_municipal_inventory(self):
        adapter = ParetsDelVallesAyuntamientoAdapter("parets-del-valles")
        forbidden = requests.HTTPError("403 Client Error: Forbidden")
        with patch.object(adapter, "_fetch_municipal", side_effect=forbidden), patch.object(
            adapter, "_rpuc_rows", side_effect=AssertionError("fallback")
        ):
            with self.assertRaises(requests.HTTPError):
                adapter.backfill_proyectos(Path("unused.jsonl"))

    def test_municipal_inventory_is_kept_when_the_town_site_responds(self):
        adapter = ParetsDelVallesAyuntamientoAdapter("parets-del-valles")
        with patch.object(
            adapter, "_fetch_municipal", return_value=(INVENTORY_HTML, SETTINGS["url"])
        ), patch.object(adapter, "_rpuc_rows", side_effect=AssertionError("fallback")):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.backfill_proyectos(Path(folder) / "proyectos.jsonl")
                written = (Path(folder) / "proyectos.jsonl").read_text(encoding="utf-8")
        self.assertEqual(stats["rows"], 1)
        self.assertIn("Pla especial Can Serra", written)
        self.assertNotIn("fallback", stats)
        records = [json.loads(line) for line in written.splitlines() if line.strip()]
        self.assertEqual(records[0]["origen"], "inventario_planeamiento")

    def test_specific_plan_documents_still_parse(self):
        rows = parse_inventory(INVENTORY_HTML, SETTINGS["url"])
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(rows[0]["documentos"]), 1)


if __name__ == "__main__":
    unittest.main()
