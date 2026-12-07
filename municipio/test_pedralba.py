from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://pedralba.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class PedralbaParserTests(unittest.TestCase):
    def test_board_keeps_non_urbanism_notice_across_pages(self) -> None:
        board_url = "https://pedralba.sedelectronica.es/board/"
        first = '''<table><tbody>''' + _row(
            "11111111-1111-4111-8111-111111111111", "Ayuda escolar", "Ayudas y Subvenciones", "04/12/2026"
        ) + '''</tbody></table><a id="pager" class="more_results" onclick="wicketAjaxGet('/next')">Más</a>'''
        second_row = _row(
            "22222222-2222-4222-8222-222222222222", "Listado de jurado", "Padrón de habitantes", "01/12/2026"
        )
        second = ('<ajax-response>'
                  f'<component id="rows"><![CDATA[{second_row}]]></component>'
                  '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
                  '</ajax-response>')

        def fetch(request):
            if request.full_url == board_url:
                return first
            if request.full_url.endswith("/next"):
                return second
            raise AssertionError(request.full_url)

        result = read_board(board_url, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Ayudas y Subvenciones", "Padrón de habitantes"})
        jurado = next(row for row in result.anuncios if row["titulo"] == "Listado de jurado")
        self.assertEqual(jurado["fecha_publicacion"], "2026-12-01")

    def test_row_parser_preserves_official_category_and_procedure(self) -> None:
        [record] = parse_rows(
            '<table>' + _row("33333333-3333-4333-8333-333333333333", "Aviso", "Anuncios", "03/12/2026") + '</table>',
            "https://pedralba.sedelectronica.es/board/",
        )
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["procedimiento"], "Procedimiento")
        self.assertEqual(record["fecha_publicacion"], "2026-12-03")


if __name__ == "__main__":
    unittest.main()
