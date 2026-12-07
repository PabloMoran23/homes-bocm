from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://lecinena.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://lecinena.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Subvenciones solicitadas</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Aviso público</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class LecinenaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_catalog_metadata(self):
        html = row("a3c42f80-45c8-4f21-8aec-f533468dcfe1", "PROGRAMA JOVEM 2026", "09/09/2026")
        items = parse_rows(html, BOARD)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["categoria"], "Anuncios")
        self.assertEqual(items[0]["procedimiento"], "Subvenciones solicitadas")
        self.assertEqual(items[0]["fecha_publicacion"], "2026-09-09")
        self.assertEqual(items[0]["url"], "https://lecinena.sedelectronica.es/preview-document/a3c42f80-45c8-4f21-8aec-f533468dcfe1")

    def test_reader_follows_show_more_and_deduplicates(self):
        first = '<table><tbody>' + row("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", "Aviso A", "01/02/2026") + '</tbody></table>' + '<a id="more1" class="more_results" onclick="wicketAjaxGet(\'?x=abc\',null)">Mostrar más</a>'
        second = ('<ajax-response><component id="more1"><![CDATA[<div id="more1" style="display:none"></div>]]></component>'
                  '<component id="rows"><![CDATA[' + '<table><tbody>' + row("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb", "Aviso B", "02/02/2026") + '</tbody></table>' + ']]></component></ajax-response>')
        calls = []

        def fetch(request):
            calls.append(request)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len({x["id"] for x in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
