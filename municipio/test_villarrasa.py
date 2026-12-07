import unittest
from unittest.mock import patch

from municipio.adapters.villarrasa import parse_inventory, VillarrasaAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class VillarrasaAdapterTests(unittest.TestCase):
    def test_inventory_contains_planning_pages_without_fabricated_dates(self):
        html = '''<div id="content-interior">
          <a href="/es/servicios/urbanismo/aprobacion-inicial-del-pgou/">Aprobación inicial del PGOU</a>
          <a href="/es/servicios/urbanismo/adaptacion-parcial-planeamiento-loua/">Adaptación parcial del planeamiento vigente</a>
          <a href="https://example.org/planeamiento">Fuera</a></div>'''
        rows = parse_inventory(html)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all("fecha" not in row for row in rows))
        self.assertTrue(all(row["url"].startswith("https://www.villarrasa.es/") for row in rows))

    def test_non_urbanism_notice_is_preserved(self):
        notice = {"id": "notice-1", "titulo": "Convocatoria de empleo público",
                  "categoria": "Empleo Público", "fecha_publicacion": "2026-11-30"}
        with patch("municipio.adapters.villarrasa.read_board", return_value=BoardResult(
                "https://ayuntamientodevillarrasa.sedelectronica.es/board/", [notice], 0, False)) as reader:
            adapter = VillarrasaAyuntamientoAdapter("villarrasa")
            result = adapter.read_anuncios("https://ayuntamientodevillarrasa.sedelectronica.es/board/")
        reader.assert_called_once()
        self.assertEqual(result.anuncios, [notice])

    def test_multiple_board_pages_are_returned_as_union(self):
        board = "https://ayuntamientodevillarrasa.sedelectronica.es/board/"
        first = '''<table><tr><td class="class_name">Bando vecinal</td><td class="class_dateFrom">01/12/2026</td><td><a href="/preview-document/11111111-1111-4111-8111-111111111111">Ver</a></td></tr></table><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '''<table><tr><td class="class_name">Aprobación de ordenanza</td><td class="class_dateFrom">02/12/2026</td><td><a href="/preview-document/22222222-2222-4222-8222-222222222222">Ver</a></td></tr></table>'''
        pages = iter([first, second])
        result = read_board(board, fetch=lambda request: next(pages), delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
