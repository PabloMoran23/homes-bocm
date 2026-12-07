"""Deterministic tests for the Jimena de la Frontera notice board wiring."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://jimenadelafrontera.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-2026/1</td>
      <td class="class_folderName">Secretaría General</td>
      <td class="class_boardCategory">Anuncios y edictos</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _page(row: str, more_url: str | None) -> str:
    button = (
        f'<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'{more_url}\')">Mostrar más</button></div>'
        if more_url else ""
    )
    return f'<table>{row}</table>{button}'


class JimenaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_document_metadata(self):
        doc_id = "11111111-1111-4111-8111-111111111111"
        row = parse_rows(_page(_row(doc_id, "Aprobación del padrón municipal", "08/07/2026"), None), BOARD)
        self.assertEqual(len(row), 1)
        self.assertEqual(row[0]["titulo"], "Aprobación del padrón municipal")
        self.assertEqual(row[0]["fecha_publicacion"], "2026-07-08")
        self.assertEqual(row[0]["categoria"], "Anuncios y edictos")
        self.assertEqual(row[0]["url"], f"https://jimenadelafrontera.sedelectronica.es/preview-document/{doc_id}")

    def test_reader_visits_multiple_pages_and_unions_all_notices(self):
        first_url = "https://jimenadelafrontera.sedelectronica.es/?page-one"
        second_url = "https://jimenadelafrontera.sedelectronica.es/?page-two"
        third_url = "https://jimenadelafrontera.sedelectronica.es/?page-three"
        first = _page(_row("11111111-1111-4111-8111-111111111111", "Bases bolsa de empleo", "01/02/2026"), first_url)
        second = _page(_row("22222222-2222-4222-8222-222222222222", "Aprobación del padrón municipal", "03/02/2026"), second_url)
        third = '<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none;"></div>]]></component></ajax-response>'
        responses = {BOARD: first, first_url: second, second_url: third}
        visited: list[str] = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return responses[request.full_url]

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(visited), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bases bolsa de empleo", "Aprobación del padrón municipal"})


if __name__ == "__main__":
    unittest.main()
