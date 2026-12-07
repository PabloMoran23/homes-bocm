"""Deterministic tests for reading all Rioja Gestiona board notices."""
from __future__ import annotations

import unittest
import html
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://sede.rioja.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://sede.rioja.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP/1</td><td class="class_folderName">Procedimiento</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Detalle</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class RiojaBoardTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_original_metadata(self):
        html = '<table>' + row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo", "02/03/2026") + '</table>'
        result = read_board(BOARD, fetch=lambda request: html, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-03-02")
        self.assertEqual(notice["url"], "https://sede.rioja.es/preview-document/00000000-0000-0000-0000-000000000001")

    def test_follows_more_and_deduplicates_across_pages(self):
        first = '<table>' + row("00000000-0000-0000-0000-000000000001", "Aviso A", "Anuncios", "02/03/2026") + '</table>' + '''<div class="more_results" id="pager"><button onclick="wicketAjaxGet('?page=next')">Mostrar más</button></div>'''
        next_page = '<table>' + row("00000000-0000-0000-0000-000000000001", "Aviso A", "Anuncios", "02/03/2026") + row("00000000-0000-0000-0000-000000000002", "Aviso B", "Empleo", "03/03/2026") + '</table>'
        calls = 0

        def fetch(request: Request) -> str:
            nonlocal calls
            calls += 1
            if calls == 1:
                return first
            return ('<ajax-response><component id="table">' + html.escape(next_page)
                    + '</component><component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
                    + '</component></ajax-response>')

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(calls, 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
