"""Deterministic tests for Salvatierra's shared Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.parse import urlparse

from municipio.gestiona_board import parse_rows, read_board

BOARD = "https://salvatierradelosbarros.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str = "01/02/2026") -> str:
    return f'''<tr><td class="class_name"><a href="https://salvatierradelosbarros.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">Bandos</td><td class="class_description">Aviso público</td>
    <td class="class_dateFrom">{date}</td></tr>'''


def _page(row: str, more: bool) -> str:
    button = ('<div id="pager"><a class="more_results" onclick="wicketAjaxGet(\'../?pageToken=next\',null,null);">Mostrar más</a></div>'
              if more else '')
    return '<table>' + row + '</table>' + button


class SalvatierraBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        rows = parse_rows(_page(_row("00000000-0000-0000-0000-000000000001", "Bando de información general"), False), BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bando de información general")
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-01")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_reader_follows_multiple_pages(self):
        first = _page(_row("00000000-0000-0000-0000-000000000001", "Aviso vecinal"), True)
        second = ('<ajax-response><component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
                  '</component><component id="rows"><![CDATA['
                  + _row("00000000-0000-0000-0000-000000000002", "Bando cultural")
                  + ']]></component></ajax-response>')
        responses = iter((first, second))
        requested = []

        def fetch(request):
            requested.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(requested), 2)


if __name__ == "__main__":
    unittest.main()
