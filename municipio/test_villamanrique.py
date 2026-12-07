"""Deterministic contract tests for the Villamanrique Gestiona source."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class VillamanriqueBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_reads_all_pages(self):
        first_url = "https://example.test/board/"
        first = (
            "<table>" + _row("00000000-0000-0000-0000-000000000001", "Bases bolsa de empleo")
            + "</table><a class=\"more_results\" href=\"javascript:wicketAjaxGet('/next-1')\">Más</a>"
        )
        second = (
            "<table>" + _row("00000000-0000-0000-0000-000000000002", "Aprobación inicial del presupuesto")
            + "</table><a class=\"more_results\" href=\"javascript:wicketAjaxGet('/next-2')\">Más</a>"
        )
        third = "<table>" + _row("00000000-0000-0000-0000-000000000003", "Bando de fiestas") + "</table>"
        pages = {first_url: first, "https://example.test/next-1": second,
                 "https://example.test/next-2": third}
        visited = []

        def fake_fetch(request: urllib.request.Request) -> str:
            visited.append(request.full_url)
            return pages[request.full_url]

        result = read_board(first_url, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(visited), 3)
        self.assertIn("empleo", result.anuncios[0]["titulo"].lower())
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")


if __name__ == "__main__":
    unittest.main()
