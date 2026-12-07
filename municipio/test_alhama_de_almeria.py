import unittest
from urllib.parse import urljoin

from municipio.adapters.alhama_de_almeria import parse_view, parse_planning_page, BOARD_URL


class AlhamaNoticeParserTests(unittest.TestCase):
    def test_includes_non_urbanism_notices_and_source_category(self):
        page = '''<html><table><tr class="domino-viewentry"><td colspan="5"><b>Empleo Público</b></td></tr>
        <tr class="domino-viewentry"><td></td><td></td><td></td><td><a href="/Servicios/Tablon/Tablon.nsf/db/abc123?OpenDocument">Convocatoria de empleo</a></td></tr></table></html>'''
        rows, next_page = parse_view(page, BOARD_URL)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_follows_all_next_pages_and_stable_ids(self):
        page1 = '''<table><tr class="domino-viewentry"><td colspan="5"><b>Alcaldía</b></td></tr>
        <tr class="domino-viewentry"><td><a href="/db/doc1?OpenDocument">Aviso 1</a></td></tr>
        <tr><td><a href="/view?OpenView&amp;Start=2">Next</a></td></tr></table>'''
        page2 = '''<table><tr class="domino-viewentry"><td colspan="5"><b>Alcaldía</b></td></tr>
        <tr class="domino-viewentry"><td><a href="/db/doc2?OpenDocument">Aviso 2</a></td></tr></table>'''
        rows1, next_page = parse_view(page1, BOARD_URL)
        self.assertEqual(next_page, urljoin(BOARD_URL, "/view?OpenView&Start=2"))
        rows2, final_page = parse_view(page2, next_page)
        self.assertIsNone(final_page)
        self.assertEqual([r["titulo"] for r in rows1 + rows2], ["Aviso 1", "Aviso 2"])
        self.assertNotEqual(rows1[0]["id"], rows2[0]["id"])
        self.assertEqual(rows1[0]["id"], parse_view(page1, BOARD_URL)[0][0]["id"])

    def test_planning_inventory_has_concrete_document_records(self):
        html = '''<table><tr class="domino-viewentry"><td colspan="5"><b>Normas en Trámite de Aprobación</b></td></tr>
        <tr class="domino-viewentry"><td><a href="/db/plan1?OpenDocument">NNSS. Adaptación parcial</a></td></tr></table>'''
        rows = parse_planning_page(html, BOARD_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "04011")
        self.assertFalse(rows[0]["publication_ready"])


if __name__ == "__main__":
    unittest.main()
