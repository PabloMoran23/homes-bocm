"""Regression coverage for Lopera's unfiltered Gestiona announcement capture."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.lopera import LoperaAyuntamientoAdapter


BOARD = "https://lopera.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">documento</a></td></tr>'
    )


class LoperaBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice(self):
        body = '<table>' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo público",
            "Empleo Público",
        ) + "</table>"
        result = LoperaAyuntamientoAdapter("lopera", {"_anuncios_fetch": lambda request: body}).read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")

    def test_reads_all_pages_and_deduplicates(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        page1 = '<table>' + _row(first_id, "Bando municipal") + '</table>' + (
        '<a id="pager" class="more_results" href="#" onclick="wicketAjaxGet(\'/next/1\')">Más</a>'
        )
        page2 = '<table>' + _row(second_id, "Aprobación de ordenanza") + '</table>' + (
        '<a id="pager" class="more_results" href="#" onclick="wicketAjaxGet(\'/next/2\')">Más</a>'
        )
        page3 = ('<ajax-response><component id="pager"><![CDATA['
                 '<div id="pager" style="display:none"></div>'
                 ']]></component></ajax-response>')
        pages = {BOARD: page1, "https://lopera.sedelectronica.es/next/1": page2,
                 "https://lopera.sedelectronica.es/next/2": page3}
        visited = []

        def fetch(request: urllib.request.Request) -> str:
            visited.append(request.full_url)
            return pages[request.full_url]

        result = LoperaAyuntamientoAdapter("lopera", {"_anuncios_fetch": fetch}).read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(visited), 3)
        self.assertTrue(any("Bando municipal" == row["titulo"] for row in result.anuncios))

    def test_missing_pager_confirmation_is_truncated(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        first = '<table>' + _row(first_id, "Aviso municipal") + '</table>' + (
            '<a id="pager" class="more_results" href="#" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        pages = {BOARD: first, "https://lopera.sedelectronica.es/next": '<table>' +
                 _row("22222222-2222-4222-8222-222222222222", "Edicto") + '</table>'}
        result = LoperaAyuntamientoAdapter("lopera", {"_anuncios_fetch": lambda request: pages[request.full_url]}).read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(result.truncated)

    def test_failed_page_preserves_rows_and_marks_truncated(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        first = '<table>' + _row(first_id, "Convocatoria de empleo público", "Empleo Público") + '</table>' + (
            '<a id="pager" class="more_results" href="#" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )

        def fetch(request):
            if request.full_url == BOARD:
                return first
            raise OSError("simulated next-page failure")

        result = LoperaAyuntamientoAdapter("lopera", {"_anuncios_fetch": fetch}).read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertTrue(result.truncated)

    def test_failed_initial_fetch_is_not_a_complete_empty_board(self):
        def fetch(_request):
            raise OSError("simulated board denial")

        result = LoperaAyuntamientoAdapter("lopera", {"_anuncios_fetch": fetch}).read_anuncios(BOARD)
        self.assertEqual(result.anuncios, [])
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
