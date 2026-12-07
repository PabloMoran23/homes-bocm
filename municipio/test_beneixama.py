"""Deterministic tests for Beneixama's shared Gestiona board capture."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://beneixama.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">General</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">' + title + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">documento</a></td></tr>'
    )


class BeneixamaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_without_filtering(self):
        html = (
            '<table>'
            + _row("11111111-1111-1111-1111-111111111111", "Reglamento de teletrabajo", "Normativa", "18/11/2026")
            + '</table>'
        )
        result = read_board(BOARD, fetch=lambda request: html, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Reglamento de teletrabajo")
        self.assertEqual(notice["categoria"], "Normativa")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-18")
        self.assertEqual(notice["url"], BOARD.replace("/board/", "/preview-document/11111111-1111-1111-1111-111111111111"))
        self.assertFalse(result.truncated)

    def test_reads_all_pages_and_deduplicates_rows(self):
        first = (
            '<table>'
            + _row("11111111-1111-1111-1111-111111111111", "Edicto de empleo", "Empleo", "01/11/2026")
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'/board/page2\')">Mostrar más</a>'
        )
        second = (
            '<table>'
            + _row("22222222-2222-2222-2222-222222222222", "Aprobación de ordenanza", "Normativa", "02/11/2026")
            + '</table>'
        )
        visited: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(visited), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Edicto de empleo", "Aprobación de ordenanza"})


if __name__ == "__main__":
    unittest.main()
