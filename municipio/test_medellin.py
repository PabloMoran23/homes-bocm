from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://medellin.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class MedellinBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notices_and_source_metadata(self):
        page = '<table>' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de becas escolares",
            "Subvenciones",
        ) + '</table>'
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de becas escolares")
        self.assertEqual(rows[0]["categoria"], "Subvenciones")
        self.assertTrue(rows[0]["url"].startswith("https://medellin.sedelectronica.es/preview-document/"))

    def test_shared_reader_follows_multiple_pages(self):
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "Bando", "Anuncios")
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = '<table>' + _row("22222222-2222-4222-8222-222222222222", "Becas", "Subvenciones") + '</table>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
