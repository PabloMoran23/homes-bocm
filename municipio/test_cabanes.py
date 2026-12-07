"""Deterministic regression coverage for Cabanes' Gestiona board reader."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://cabanes.sedelectronica.es/board/"


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_description">Descripción</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class CabanesBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        pages = [
            '<table class="board">' + _row(first_id, "Convocatoria de empleo") +
            '</table><a class="more_results" href="#" '
            "onclick=\"wicketAjaxGet('/board/page2')\">Mostrar más</a>",
            '<table>' + _row(second_id, "Bando de fiestas") + '</table>',
        ]
        requested = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return pages[len(requested) - 1]

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([a["titulo"] for a in result.anuncios], [
            "Convocatoria de empleo", "Bando de fiestas",
        ])
        self.assertEqual(len({a["id"] for a in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
