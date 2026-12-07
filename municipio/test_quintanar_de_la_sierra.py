from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.quintanar_de_la_sierra import parse_plau_inventory
from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str, published: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://quintanardelasierra.sedelectronica.es/preview-document/{document_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Tablón municipal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


class QuintanarNoticeReaderTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_category_and_date(self):
        page = '<table class="AdvertisementBoardListPanel">' + _row(
            "cef85fa1-b371-41d4-9640-2f9045832313",
            "Anuncio renovación juez de paz sustituto",
            "Anuncios",
            "04/12/2026",
        ) + "</table>"
        result = read_board(
            "https://quintanardelasierra.sedelectronica.es/board/",
            fetch=lambda request: page,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(notice["titulo"], "Anuncio renovación juez de paz sustituto")
        self.assertIn("preview-document/cef85fa1-b371-41d4-9640-2f9045832313", notice["url"])

    def test_wicket_pagination_visits_second_page_and_finishes(self):
        board = "https://quintanardelasierra.sedelectronica.es/board/"
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("11111111-b371-41d4-9640-2f9045832313", "Bando de limpieza", "Bandos", "01/12/2026")
            + '</table><div id="pager"><a class="more_results" onclick="wicketAjaxGet(\'next-page\')">Más</a></div>'
        )
        second = (
            '<ajax-response><component id="listing"><![CDATA['
            + _row("22222222-b371-41d4-9640-2f9045832313", "Aprobación de ordenanza", "Normativa", "02/12/2026")
            + ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(board, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["categoria"] for notice in result.anuncios}, {"Bandos", "Normativa"})


class QuintanarPlanningParserTests(unittest.TestCase):
    def test_extracts_published_date_approval_and_official_document(self):
        page = '''<h1>QUINTANAR DE LA SIERRA</h1><h2>Código INE: <span>09289</span></h2>
          <table><tr><td>PU</td><td>NUM</td><td><a onclick="doGoBoletin('289983', '09289-PU-20131112-289983')">12/11/2013</a></td>
          <td>01/10/2013</td><td>NORMAS URBANÍSTICAS MUNICIPALES.</td><td></td></tr></table>'''
        records = parse_plau_inventory(page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fecha_publicacion"], "2013-11-12")
        self.assertEqual(records[0]["fecha_aprob"], "2013-10-01")
        self.assertIn("cDocId=289983", records[0]["url_documento"])


if __name__ == "__main__":
    unittest.main()
