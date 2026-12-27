import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from municipio.adapters.les_franqueses_del_valles import (
    INE,
    LesFranquesesDelVallesAyuntamientoAdapter,
    parse_projects,
    parse_rpuc_planning,
)
from municipio.onboarding_snapshot import reviewed_records


def _payload(rows, totals=None):
    return {"totals": len(rows) if totals is None else totals, "llistat": rows}


FRANQUESES_ROW = {
    "codi": "12345",
    "municipi": "Les Franqueses del Vallès",
    "instrumentca": "Modificació puntual del POUM",
    "tema": "Modificació del planejament urbanístic de l'escola de música",
    "vigencia": "SI",
    "data": "2026-02-04 00:00:00.0",
    "nomComplet": "2025 / 001234 / B",
}

OTHER_ROW = {
    "codi": "252472",
    "municipi": "Barcelona",
    "instrumentca": "Pla territorial general",
    "tema": "Pla territorial metropolità de Barcelona",
    "vigencia": "SI",
    "data": "2010-05-12 00:00:00.0",
}

ARTICLE_HTML = (
    "<h1>Aprovada la modificació del planejament urbanístic de la música</h1>"
    '<div class="date">Dimecres, 4 de febrer de 2026</div>'
    '<div class="ddbbtext">La comissió ha aprovat la modificació.</div>'
)


class FranquesesTests(unittest.TestCase):
    def test_article_publication_is_not_approval_date(self):
        html='<h1>Aprovada la modificació del planejament urbanístic de la música</h1><div class="date">Dimecres, 4 de febrer de 2026</div><div class="ddbbtext">La comissió ha aprovat la modificació.</div>'
        row=parse_projects(html)[0]
        self.assertEqual(row['fecha_publicacion'],'2026-02-04')
        self.assertIsNone(row['fecha_aprob'])
    def test_generic_service_not_project(self):
        self.assertEqual(parse_projects('<h1>Planificació</h1><div class="ddbbtext">Llicències</div>'),[])

    def test_listing_discovers_real_details_only(self):
        from municipio.adapters.les_franqueses_del_valles import LesFranquesesDelVallesAyuntamientoAdapter as A
        html='<a href="/actualitat/noticies/real.html">Aprovada la modificació del planejament urbanístic</a><a href="https://external.test/actualitat/noticies/fake.html">Aprovada la modificació del planejament urbanístic</a>'
        self.assertEqual(A.discover_projects(html),['https://www.lesfranqueses.cat/actualitat/noticies/real.html'])

    def test_ine_is_les_franqueses(self):
        self.assertEqual(INE, "08086")

    def test_rpuc_keeps_local_instruments_and_drops_other_towns(self):
        rows = parse_rpuc_planning(_payload([FRANQUESES_ROW, OTHER_ROW]))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "les-franqueses-del-valles-rpuc-12345")
        self.assertEqual(rows[0]["codigo_ine"], "08086")
        self.assertEqual(rows[0]["fecha"], "2026-02-04")
        self.assertEqual(rows[0]["origen"], "planejament_municipal")
        kept = reviewed_records(Path("proyectos.jsonl"), rows)
        self.assertEqual(len(kept), 1)

    def test_incomplete_rpuc_page_fails_closed(self):
        with self.assertRaises(ValueError):
            parse_rpuc_planning(_payload([FRANQUESES_ROW], totals=2))

    def test_unreachable_town_site_reads_rpuc(self):
        adapter = LesFranquesesDelVallesAyuntamientoAdapter(
            "les-franqueses-del-valles", {"max_listing_pages": 1}
        )
        timeout = URLError("SSL: UNEXPECTED_EOF_WHILE_READING")
        with patch.object(adapter, "_municipal_rows", side_effect=timeout), patch.object(
            adapter, "_fetch_rpuc", return_value=_payload([FRANQUESES_ROW, OTHER_ROW])
        ):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.update_proyectos(
                    Path(folder) / "proyectos.jsonl", Path(folder) / "state.json"
                )
                written = (Path(folder) / "proyectos.jsonl").read_text(encoding="utf-8")
        self.assertEqual(stats["rows"], 1)
        self.assertEqual(stats["fallback"], "municipal_tls")
        self.assertIn("les-franqueses-del-valles-rpuc-12345", written)
        self.assertNotIn("252472", written)

    def test_http_error_does_not_replace_the_municipal_inventory(self):
        adapter = LesFranquesesDelVallesAyuntamientoAdapter(
            "les-franqueses-del-valles", {"max_listing_pages": 1}
        )
        forbidden = HTTPError(
            "https://www.lesfranqueses.cat", 403, "Forbidden", hdrs=None, fp=None
        )
        with patch.object(adapter, "_municipal_rows", side_effect=forbidden), patch.object(
            adapter, "_rpuc_rows", side_effect=AssertionError("fallback")
        ):
            with self.assertRaises(HTTPError):
                adapter.backfill_proyectos(Path("unused.jsonl"))

    def test_municipal_article_is_kept_when_the_town_site_responds(self):
        adapter = LesFranquesesDelVallesAyuntamientoAdapter(
            "les-franqueses-del-valles", {"max_listing_pages": 1}
        )
        municipal = parse_projects(ARTICLE_HTML, "https://www.lesfranqueses.cat/actualitat/noticies/musica.html")
        with patch.object(adapter, "_municipal_rows", return_value=(municipal, 1)), patch.object(
            adapter, "_rpuc_rows", side_effect=AssertionError("fallback")
        ):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.backfill_proyectos(Path(folder) / "proyectos.jsonl")
                written = (Path(folder) / "proyectos.jsonl").read_text(encoding="utf-8")
        self.assertGreaterEqual(stats["rows"], 1)
        self.assertIn("modificació del planejament urbanístic", written)
        self.assertNotIn("fallback", stats)
        records = [json.loads(line) for line in written.splitlines() if line.strip()]
        self.assertTrue(all(row.get("origen") == "noticia_municipal_proyecto" for row in records))


if __name__ == "__main__":
    unittest.main()
