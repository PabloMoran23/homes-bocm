"""Deterministic tests for Pegalajar's source contract and paging behavior."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">PDF</a></td></tr>'
    )


class PegalajarBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_all_pages(self):
        board = "https://pegalajar.sedelectronica.es/board/"
        doc1, doc2 = "11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"
        first = (
            _row(doc1, "Convocatoria de empleo público", "02/12/2026")
            + """<div class="more_results" id="pager"><button onclick="wicketAjaxGet('/next',null)">Mostrar más</button></div>"""
        )
        second = (
            '<ajax-response><component id="table"><![CDATA[' + _row(doc2, "Exposición de ordenanza", "01/12/2026") +
            ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        calls = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(board, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(result.anuncios[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(result.anuncios[1]["titulo"], "Exposición de ordenanza")
        self.assertEqual(calls, [board, "https://pegalajar.sedelectronica.es/next"])


if __name__ == "__main__":
    unittest.main()
