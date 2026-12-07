"""Deterministic parser and shared Gestiona pagination contract tests."""
from __future__ import annotations

import html
import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://bonreposimirambell.sedelectronica.es/board/"


def row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">'
        + title
        + '</a></td><td class="class_dateFrom">04/12/2026</td>'
        '<td class="class_folderCode">EXP-2026/7</td>'
        '<td class="class_boardCategory">Òrgans col·legiats</td></tr>'
    )


class BonreposBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        notice = row("11111111-1111-4111-8111-111111111111", "ACTA DEL PLE 2026-0007")
        parsed = parse_rows(notice, BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "ACTA DEL PLE 2026-0007")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(parsed[0]["categoria"], "Òrgans col·legiats")
        self.assertTrue(parsed[0]["url"].startswith("https://bonreposimirambell.sedelectronica.es/preview-document/"))

    def test_shared_reader_collects_all_pages(self):
        first = (
            '<table><tbody>'
            + row("11111111-1111-4111-8111-111111111111", "ACTA DEL PLE 2026-0007")
            + '</tbody></table><a id="pager" class="more_results" '
            'onclick="wicketAjaxGet(\'/board/page2\')">Més publicacions</a>'
        )
        second_row = row("22222222-2222-4222-8222-222222222222", "EDICTE ORDENANÇA")
        response = (
            '<ajax-response><component id="rows">' + html.escape(second_row)
            + '</component><component id="pager">'
            + html.escape('<div id="pager" style="display:none"></div>')
            + '</component></ajax-response>'
        )
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else response

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(calls, [BOARD, "https://bonreposimirambell.sedelectronica.es/board/page2"])


if __name__ == "__main__":
    unittest.main()
