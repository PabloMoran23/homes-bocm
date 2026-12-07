from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://panton.sedelectronica.gal/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">12/2026</td>
      <td class="class_folderName">Procedemento</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descrición</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


class PantonBoardTests(unittest.TestCase):
    board = "https://panton.sedelectronica.gal/board/"

    def test_non_urbanism_notice_preserves_original_category_and_date(self):
        html = _row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "Convocatoria de emprego", "Emprego Público", "04/11/2026")
        rows = parse_rows(html, self.board)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Emprego Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-04")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_reader_follows_more_page_and_deduplicates(self):
        first_row = _row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "Bando de auga", "Bandos", "02/12/2026")
        second_row = _row("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "Anuncio de padrón", "Padrón", "01/12/2026")
        first = f'''<table><tbody>{first_row}</tbody></table>
          <div class="more_results" id="idpager"><button onclick="wicketAjaxGet('/next')">Máis</button></div>'''
        response = ("<ajax-response>"
                    '<component id="idpager"><![CDATA[<div id="idpager" style="display:none"></div>]]></component>'
                    f'<component id="idtable"><![CDATA[{second_row}]]></component>'
                    "</ajax-response>")
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else response

        result = read_board(self.board, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["categoria"] for x in result.anuncios], ["Bandos", "Padrón"])


if __name__ == "__main__":
    unittest.main()
