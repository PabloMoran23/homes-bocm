from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from municipio.adapters.santa_perpetua_de_mogoda import (
    INE_MUN,
    SantaPerpetuaDeMogodaAyuntamientoAdapter,
    parse_rpuc_planning,
)
from municipio.onboarding_snapshot import reviewed_records


def _payload(rows, totals=None):
    return {"totals": len(rows) if totals is None else totals, "llistat": rows}


SANTA_ROW = {
    "codi": "87113",
    "municipi": "Santa Perpètua de Mogoda",
    "instrumentca": "Pla general d'ordenació urbana",
    "tema": "Pla general d'ordenació",
    "vigencia": "SI",
    "data": "1997-01-29 00:00:00.0",
    "nomComplet": "1995 / 001004 / B",
}

OTHER_ROW = {
    "codi": "252472",
    "municipi": "Barcelona",
    "instrumentca": "Pla territorial general",
    "tema": "Pla territorial metropolità de Barcelona",
    "vigencia": "SI",
    "data": "2010-05-12 00:00:00.0",
}

ARTICLE_HTML = """
<ul>
  <li class="article-item">
    <p class="subtitle">Aprovació inicial de la modificació puntual del PGM 2024/1234</p>
    <div class="date">12/03/2024</div>
    <a href="/ajuntament/normativa/urbanisme/pgm-2024">Fitxa</a>
  </li>
</ul>
"""


class SantaPerpetuaPlanningTests(unittest.TestCase):
    def test_ine_is_santa_perpetua(self):
        self.assertEqual(INE_MUN, "08260")

    def test_rpuc_keeps_local_instruments_and_drops_other_towns(self):
        rows = parse_rpuc_planning(_payload([SANTA_ROW, OTHER_ROW]))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "santa-perpetua-de-mogoda-rpuc-87113")
        self.assertEqual(rows[0]["codigo_ine"], "08260")
        self.assertEqual(rows[0]["fecha"], "1997-01-29")
        self.assertEqual(rows[0]["origen"], "planejament_municipal")
        kept = reviewed_records(Path("proyectos.jsonl"), rows)
        self.assertEqual(len(kept), 1)

    def test_incomplete_rpuc_page_fails_closed(self):
        with self.assertRaises(ValueError):
            parse_rpuc_planning(_payload([SANTA_ROW], totals=2))

    def test_unreachable_town_site_reads_rpuc(self):
        adapter = SantaPerpetuaDeMogodaAyuntamientoAdapter(
            "santa-perpetua-de-mogoda", {"request_delay_s": 0}
        )
        timeout = URLError("SSL_ERROR_SYSCALL")
        with patch.object(adapter, "_fetch_result", return_value=(None, timeout)), patch.object(
            adapter, "_fetch_rpuc", return_value=_payload([SANTA_ROW, OTHER_ROW])
        ):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.update_proyectos(
                    Path(folder) / "proyectos.jsonl", Path(folder) / "state.json"
                )
                written = (Path(folder) / "proyectos.jsonl").read_text(encoding="utf-8")
        self.assertEqual(stats["rows"], 1)
        self.assertEqual(stats["fallback"], "municipal_tls")
        self.assertIn("santa-perpetua-de-mogoda-rpuc-87113", written)
        self.assertNotIn("252472", written)

    def test_http_error_does_not_replace_the_municipal_inventory(self):
        adapter = SantaPerpetuaDeMogodaAyuntamientoAdapter(
            "santa-perpetua-de-mogoda", {"request_delay_s": 0}
        )
        forbidden = HTTPError("https://www.staperpetua.cat", 403, "Forbidden", hdrs=None, fp=None)
        with patch.object(adapter, "_fetch_result", return_value=(None, forbidden)), patch.object(
            adapter, "_rpuc_rows", side_effect=AssertionError("fallback")
        ):
            with self.assertRaises(HTTPError):
                adapter.backfill_proyectos(Path("unused.jsonl"))

    def test_municipal_article_is_kept_when_the_town_site_responds(self):
        adapter = SantaPerpetuaDeMogodaAyuntamientoAdapter(
            "santa-perpetua-de-mogoda", {"request_delay_s": 0}
        )
        with patch.object(adapter, "_fetch_result", return_value=(ARTICLE_HTML, None)), patch.object(
            adapter, "_rpuc_rows", side_effect=AssertionError("fallback")
        ):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.backfill_proyectos(Path(folder) / "proyectos.jsonl")
                written = (Path(folder) / "proyectos.jsonl").read_text(encoding="utf-8")
        self.assertGreaterEqual(stats["rows"], 1)
        self.assertIn("modificació puntual del PGM", written)
        self.assertNotIn("fallback", stats)
        records = [json.loads(line) for line in written.splitlines() if line.strip()]
        self.assertTrue(all(row.get("origen") != "referencia_portal" for row in records))


if __name__ == "__main__":
    unittest.main()
