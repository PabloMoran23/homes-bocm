"""Deterministic tests for Villamiel de Toledo's Gestiona notice board."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://villamieldetoledo.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">documento</a></td></tr>'
    )


def page(record: str, more: bool = False) -> str:
    tail = (
        '<div id="pager"><a class="more_results" '
        'onclick="wicketAjaxGet(\'/board?x=next\')">Mostrar más</a></div>'
        if more else ""
    )
    return '<table>' + record + '</table>' + tail


class VillamielGestionaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_category(self) -> None:
        html = (
            '<div>AdvertisementBoardListPanel</div>'
            + row("11111111-1111-1111-1111-111111111111", "Bando de limpieza", "Anuncios")
        )
        # A visible record is sufficient to validate row parsing without
        # depending on current municipal notices or network state.
        from municipio.gestiona_board import parse_rows

        notices = parse_rows(html, BOARD)
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["titulo"], "Bando de limpieza")
        self.assertEqual(notices[0]["categoria"], "Anuncios")
        self.assertIn("gestiona-", notices[0]["id"])

    def test_reader_follows_pagination_and_deduplicates(self) -> None:
        first = page(
            row("11111111-1111-1111-1111-111111111111", "Bando", "Anuncios"),
            more=True,
        )
        second = (
            '<ajax-response><component id="results"><![CDATA['
            + row("22222222-2222-2222-2222-222222222222", "Bases de empleo", "Empleo")
            + ']]></component></ajax-response>'
        )
        responses = iter((first, second))
        seen_requests = []

        def fetch(request):
            seen_requests.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(seen_requests), 2)
        self.assertEqual(
            {notice["titulo"] for notice in result.anuncios},
            {"Bando", "Bases de empleo"},
        )


if __name__ == "__main__":
    unittest.main()
