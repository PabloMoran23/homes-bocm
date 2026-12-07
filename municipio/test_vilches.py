"""Deterministic checks for Vilches's Gestiona announcement capture."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://vilches.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str = "07/12/2026") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Publicación de anuncios</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + title + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<a href="/preview-document/' + doc_id + '">documento</a></tr>'
    )


class VilchesBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self):
        page = '<table>' + _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo") + '</table>'

        def fetch(request: urllib.request.Request) -> str:
            return page

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Publicación de anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-07")
        self.assertTrue(notice["url"].startswith("https://vilches.sedelectronica.es/preview-document/"))

    def test_follows_pagination_and_deduplicates(self):
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "Empleo municipal") + '</table>'
            '<a class="more_results" id="pager" href="#" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        second = '<ajax-response>' + _row("22222222-2222-4222-8222-222222222222", "Anuncio cultural") + '</ajax-response>'
        calls = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(calls, [BOARD, "https://vilches.sedelectronica.es/next"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {"Empleo municipal", "Anuncio cultural"})


if __name__ == "__main__":
    unittest.main()
