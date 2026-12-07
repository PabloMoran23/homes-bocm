"""Deterministic contract tests for the Benlloc municipal board configuration."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://benlloch.sedelectronica.es/board/"


def row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Secretaría</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_dateFrom">06/11/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class BenllocBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo público")
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-11-06")
        self.assertEqual(records[0]["url"], "https://benlloch.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_collects_multiple_pages(self):
        first = ("<table>" + row("11111111-1111-4111-8111-111111111111", "Convocatoria")
                 + '</table><a id="pager" class="more_results" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>')
        second = "<table>" + row("22222222-2222-4222-8222-222222222222", "Aprobación de presupuesto") + "</table>"
        pages = iter((first, second))

        def fake_fetch(request):
            return next(pages)

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({a["titulo"] for a in result.anuncios}, {"Convocatoria", "Aprobación de presupuesto"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
