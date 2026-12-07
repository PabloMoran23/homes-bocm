import unittest
from unittest.mock import patch

from municipio.adapters.brea_de_aragon import SOURCE, parse_inventory
from municipio.gestiona_board import parse_rows, read_board


class BreaDeAragonTests(unittest.TestCase):
    def test_planning_inventory_has_both_official_documents(self):
        page = '''<a href="/download/85/">PGOU Planos Ordenación de Brea de Aragón</a>
                   <a href="/download/84/">PGOU Normas Urbanísticas de Brea de Aragón</a>'''
        rows = parse_inventory(page)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row["url"].startswith("https://") for row in rows))
        self.assertEqual({row["tipo"] for row in rows}, {"planeamiento_urbanistico"})

    def test_rejects_unrecognized_inventory(self):
        with self.assertRaises(ValueError):
            parse_inventory('<a href="/download/1/">Ordenanza</a>')

    def test_non_urbanism_notice_is_preserved(self):
        page = '''<table><tr><td class="class_name">Convocatoria de empleo</td>
          <td class="class_folderCode">EXP-1</td><td class="class_folderName">Empleo</td>
          <td class="class_boardCategory">Personal</td><td class="class_dateFrom">02/12/2026</td>
          <td><a href="/preview-document/12345678-1234-1234-1234-123456789abc">Ver</a></td></tr></table>'''
        rows = parse_rows(page, "https://breadearagon.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertIn("sedelectronica.es/preview-document/", rows[0]["url"])

    def test_board_capture_fixture_contains_multiple_rows_without_pager_assumption(self):
        page = '''<table><tr><td class="class_name">Presupuesto</td></tr>
          <tr><td class="class_name">Censo electoral</td></tr></table>'''
        self.assertEqual(len(parse_rows(page, SOURCE.replace("breadearagon.es/oficina-virtual/plan-general-urbano/", "breadearagon.sedelectronica.es/board/"))), 2)

    def test_gestiona_reader_follows_next_page(self):
        board = "https://breadearagon.sedelectronica.es/board/"
        first = '''<table><tr><td class="class_name">Presupuesto</td></tr></table>
          <a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '<table><tr><td class="class_name">Convocatoria de empleo</td></tr></table>'
        pages = iter((first, second))

        def fake_fetch(request):
            return next(pages)

        with patch("municipio.gestiona_board._opener"):
            result = read_board(board, fetch=fake_fetch, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Presupuesto", "Convocatoria de empleo"])


if __name__ == "__main__":
    unittest.main()
