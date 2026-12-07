"""Deterministic tests for Agudo's Gestiona board configuration and reader."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://agudo.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">ver</a></td></tr>'
    )


class AgudoBoardTests(unittest.TestCase):
    def test_non_urban_notice_is_kept_with_source_category(self):
        html = row("637b44f7-1c86-40c5-bdb1-0328f878dad9", "ANUNCIO LLEGA700", "Anuncios")
        parsed = parse_rows(html, BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "ANUNCIO LLEGA700")
        self.assertEqual(parsed[0]["categoria"], "Anuncios")
        self.assertEqual(parsed[0]["url"], "https://agudo.sedelectronica.es/preview-document/637b44f7-1c86-40c5-bdb1-0328f878dad9")

    def test_reader_collects_multiple_pages_without_filtering(self):
        first = (
            '<table>' + row("637b44f7-1c86-40c5-bdb1-0328f878dad9", "ANUNCIO LLEGA700", "Anuncios") + '</table>'
            "<a class=\"more_results\" id=\"more\" href=\"#\" onclick=\"wicketAjaxGet('/next')\">Más</a>"
        )
        second = '<table>' + row("1dbddd2b-e969-43b4-8c88-46702db2113e", "BASES DE EMPLEO", "Empleo Público") + '</table>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r["categoria"] for r in result.anuncios], ["Anuncios", "Empleo Público"])


if __name__ == "__main__":
    unittest.main()
