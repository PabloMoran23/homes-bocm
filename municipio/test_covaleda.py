from __future__ import annotations

import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://covaleda.sedelectronica.es/board/"


def row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento</td>
    <td class="class_boardCategory">Bandos</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">06/12/2026</td></tr>'''


class CovaledaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        source = row("11111111-1111-4111-8111-111111111111", "Bando sobre horarios de fiestas")
        parsed = parse_rows(source, BOARD)
        self.assertEqual(len(parsed), 1)
        item = parsed[0]
        self.assertEqual(item["titulo"], "Bando sobre horarios de fiestas")
        self.assertEqual(item["categoria"], "Bandos")
        self.assertEqual(item["procedimiento"], "Procedimiento")
        self.assertEqual(item["fecha_publicacion"], "2026-12-06")
        self.assertTrue(item["url"].startswith("https://covaleda.sedelectronica.es/"))

    def test_reader_follows_multiple_pages(self):
        first = row("11111111-1111-4111-8111-111111111111", "Aviso municipal") + '''
        <div class="more_results" id="id26"><a onclick="wicketAjaxGet('../?page=2')">Más</a></div>'''
        second = row("22222222-2222-4222-8222-222222222222", "Bando de fiestas")
        # The Wicket response hides the pager to signal the confirmed final page.
        last = f'''<ajax-response><component id="id26"><![CDATA[<div id="id26" style="display:none"></div>]]></component>
        <component id="id11"><![CDATA[{second}]]></component></ajax-response>'''
        requests = []

        def fetch(req: urllib.request.Request) -> str:
            requests.append(req.full_url)
            return first if len(requests) == 1 else last

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso municipal", "Bando de fiestas"])


if __name__ == "__main__":
    unittest.main()
