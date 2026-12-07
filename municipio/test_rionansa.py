import unittest
from unittest.mock import patch

from municipio.adapters import rionansa
from municipio.gestiona_board import BoardResult


class Response:
    def __init__(self, url, text):
        self.url = url
        self.text = text

    def raise_for_status(self):
        return None


class RionansaAdapterTests(unittest.TestCase):
    def test_archive_parser_keeps_employment_notice_and_explicit_date(self):
        html = """<main><h1>Empleo Público</h1>
        <div class='elementor-tab-content'><p>16/04/2026 – CONVOCATORIA Y BASES PARA UNA PLAZA</p>
        <ul><li><a href='/wp-content/uploads/bases.pdf'>Bases de convocatoria</a></li></ul></div></main>"""
        rows = rionansa._archive_records("empleo_publico", rionansa.ARCHIVES["empleo_publico"], html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "CONVOCATORIA Y BASES PARA UNA PLAZA")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-04-16")
        self.assertTrue(rows[0]["url"].endswith("/wp-content/uploads/bases.pdf"))
        self.assertTrue(rows[0]["id"].startswith("rionansa-empleo_publico-"))

    @patch("municipio.adapters.rionansa.read_board")
    @patch("municipio.adapters.rionansa.requests.Session")
    def test_read_anuncios_follows_archive_pagination_and_unions_sources(self, session_cls, read_board_mock):
        read_board_mock.return_value = BoardResult(
            board_url=rionansa.BOARD_URL,
            anuncios=[{"id": "gestiona-1", "titulo": "Aprobación inicial del presupuesto", "url": rionansa.BOARD_URL}],
            clicks=0,
            truncated=False,
        )
        session = session_cls.return_value
        first_url = rionansa.ARCHIVES["ordenanzas_anuncios"]
        next_url = "https://aytorionansa.com/ayuntamiento/ordenanzas-y-anuncios/page/2/"
        session.get.side_effect = [
            Response(first_url, """<main><p>01/02/2025 – Aprobación de ordenanza</p>
            <a class='next' href='/ayuntamiento/ordenanzas-y-anuncios/page/2/'>Siguiente</a></main>"""),
            Response(next_url, "<main><p>03/04/2025 – Aviso de corte de agua</p></main>"),
            Response(rionansa.ARCHIVES["empleo_publico"], "<main><h1>Empleo Público</h1></main>"),
        ]
        result = rionansa.RionansaAyuntamientoAdapter("rionansa").read_anuncios(rionansa.BOARD_URL)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)
        titles = {row["titulo"] for row in result.anuncios}
        self.assertIn("Aprobación inicial del presupuesto", titles)
        self.assertIn("Aprobación de ordenanza", titles)
        self.assertIn("Aviso de corte de agua", titles)

    def test_planning_inventory_deduplicates_pgou_files_without_dates_or_coordinates(self):
        html = """<main>
        <a href='/wp-content/uploads/memoria.pdf'>MEMORIA Y ANEJOS (AI PGOU 2014)</a>
        <a href='/wp-content/uploads/ordenanzas.pdf'>ORDENANZAS (AI PGOU 2014)</a>
        <a href='/wp-content/uploads/normas.pdf'>NORMAS SUBSIDIARIAS DE PLANEAMIENTO MUNICIPAL (1993)</a>
        </main>"""
        rows = rionansa._planning_records(html)
        self.assertEqual(len(rows), 2)
        pgou = next(row for row in rows if row["id"] == "rionansa-plan-pgou-2014")
        self.assertEqual(len(pgou["documentos"]), 2)
        self.assertFalse(pgou["publication_ready"])
        self.assertNotIn("fecha_publicacion", pgou)
        self.assertNotIn("lat", pgou)


if __name__ == "__main__":
    unittest.main()
