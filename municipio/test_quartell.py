"""Deterministic tests for Quartell's Gestiona notice capture configuration."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD_URL = "https://quartell.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str = "Anuncis") -> str:
    return f'''<tr><td class="class_name"><a href="https://quartell.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Procediment</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Publicació</td>
<td class="class_dateFrom">06/12/2026</td></tr>'''


class QuartellBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_metadata(self):
        page = row("00000000-0000-0000-0000-000000000001", "Convocatòria d'ocupació", "Ocupació")
        parsed = parse_rows(page, BOARD_URL)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Convocatòria d'ocupació")
        self.assertEqual(parsed[0]["categoria"], "Ocupació")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(parsed[0]["url"], "https://quartell.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000001")

    def test_reads_more_than_one_page(self):
        first = f'''<html><table>{row("00000000-0000-0000-0000-000000000001", "Notice one")}</table>
<div id="pager"><a class="more_results" onclick="wicketAjaxGet('/board/?wicket:interface=:1:board:more')">Mostrar más</a></div></html>'''
        second_row = row("00000000-0000-0000-0000-000000000002", "Notice two", "Urbanisme")
        second = f'<ajax-response><component id="results"><![CDATA[<table>{second_row}</table>]]></component></ajax-response>'
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD_URL, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([notice["titulo"] for notice in result.anuncios], ["Notice one", "Notice two"])


if __name__ == "__main__":
    unittest.main()
