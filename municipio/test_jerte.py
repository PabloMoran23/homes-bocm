"""Deterministic tests for Jerte's shared Gestiona notice-board setup."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD_URL = "https://jerte.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, procedure: str) -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">' + procedure + "</td>"
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_description">Public notice</td>'
        '<td class="class_dateFrom">06/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">document</a></td></tr>'
    )


class JerteGestionaReaderTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_follows_next_page(self):
        first = (
            '<table><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Employment notice", "Empleo Público", "Selection")
            + '</tbody></table><a id="pager" class="more_results" '
            'onclick="wicketAjaxGet(\'/next-page\')">More</a>'
        )
        second = (
            '<ajax-response><component id="table"><![CDATA['
            '<table><tbody>'
            + _row("22222222-2222-4222-8222-222222222222", "Town plan notice", "Urbanismo", "Planning")
            + '</tbody></table>'
            ']]></component></ajax-response>'
        )
        requests = []

        def fetch(request):
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(BOARD_URL, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Employment notice", "Town plan notice"])
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-06")
        self.assertTrue(result.anuncios[0]["url"].startswith("https://jerte.sedelectronica.es/preview-document/"))


if __name__ == "__main__":
    unittest.main()
