"""Deterministic tests for Santo Tomé's configured municipal notice reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://santotome.sedelectronica.es/board/"


def row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class SantoTomeBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        page = row("11111111-1111-1111-1111-111111111111", "Convocatoria de empleo público")
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        self.assertIn("empleo público", result.anuncios[0]["titulo"])
        self.assertFalse(result.truncated)

    def test_reads_all_pages_and_deduplicates(self):
        first = (
            '<div id="pager"><a class="more_results" '
            "href=\"javascript:wicketAjaxGet('/next')\">Mostrar más</a></div>"
            + row("11111111-1111-1111-1111-111111111111", "Aviso municipal")
        )
        second = (
            '<ajax-response><component id="pager">'
            '&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
            '</component><component id="results">'
            + row("22222222-2222-2222-2222-222222222222", "Subvención municipal")
            + '</component></ajax-response>'
        )
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(calls, [BOARD, "https://santotome.sedelectronica.es/next"])


if __name__ == "__main__":
    unittest.main()
