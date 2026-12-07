from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://alcorisa.sedelectronica.es/board/"


def row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">03/12/2026</td></tr>'''


class AlcorisaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        page = '<table>' + row("11111111-1111-4111-8111-111111111111", "Aprobación de padrón municipal") + '</table>'
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Aprobación de padrón municipal")
        self.assertEqual(records[0]["url"], "https://alcorisa.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(records[0]["categoria"], "Anuncios")

    def test_reader_follows_show_more_and_deduplicates(self):
        first = ('<div id="board"><table>' + row("11111111-1111-4111-8111-111111111111", "Padrón")
                 + '</table><a class="more_results" href="#" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a></div>')
        second = '<table>' + row("11111111-1111-4111-8111-111111111111", "Padrón") + row("22222222-2222-4222-8222-222222222222", "Tasa municipal") + '</table>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, max_clicks=3, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(calls, [BOARD, "https://alcorisa.sedelectronica.es/next"])


if __name__ == "__main__":
    unittest.main()
