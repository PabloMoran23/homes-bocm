from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.samos import PLANNING_URL, parse_planning_inventory
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://concellosamos.sedelectronica.gal/board/"


def _row(doc_id: str, title: str, category: str, date: str, number: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://concellosamos.sedelectronica.gal/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{number}/2026</td>
      <td class="class_folderName">Procedemento Xenérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción oficial</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _board(*rows: str, more: bool = False) -> str:
    link = '<div class="more_results" id="more"><a onclick="wicketAjaxGet(\'../?page-token\',null,null)">Mostrar máis</a></div>' if more else ""
    return '<table class="AdvertisementBoardListPanel">' + "".join(rows) + "</table>" + link


class SamosNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = _board(_row("11111111-1111-4111-8111-111111111111", "Anuncio de cobranza", "Anuncios", "01/12/2026", "15"))
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["procedimiento"], "Procedemento Xenérico")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(records[0]["url"], "https://concellosamos.sedelectronica.gal/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_visits_next_page_and_unions_all_notices(self):
        first = _board(_row("11111111-1111-4111-8111-111111111111", "Bando", "Anuncios", "01/12/2026", "15"), more=True)
        second = _board(_row("22222222-2222-4222-8222-222222222222", "Lista de admitidos", "Emprego Público", "02/12/2026", "16"))
        responses = iter((first, second))
        requested = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Anuncios", "Emprego Público"})


class SamosPlanningTests(unittest.TestCase):
    def test_siotuga_samos_inventory_row(self):
        page = '''<table><tr><td>27055</td><td>Samos</td><td>Delimitación do solo urbano</td>
          <td>1995-09-29</td><td>Sen planeamento xeral</td><td>
          <a href="inventario.php?inv=1&amp;idconcello=27055">Inventario</a></td></tr>
          <tr><td>27054</td><td>Another</td><td>Other plan</td><td>2000-01-01</td><td>State</td><td></td></tr></table>'''
        records = parse_planning_inventory(page, PLANNING_URL)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fecha_aprobacion"], "1995-09-29")
        self.assertEqual(records[0]["estado_planeamiento"], "Sen planeamento xeral")
        self.assertIn("siotuga.xunta.gal", records[0]["url"])


if __name__ == "__main__":
    unittest.main()
