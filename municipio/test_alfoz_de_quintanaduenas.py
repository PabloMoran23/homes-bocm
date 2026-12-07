from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://alfozdequintanaduenas.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


def _page(rows: str, more_url: str = "") -> str:
    more = (
        '<a class="more_results" href="#" '
        'onclick="wicketAjaxGet(\'' + more_url + '\');return false">Mostrar más</a>'
        if more_url else ""
    )
    return '<table>' + rows + '</table>' + more


class AlfozNoticeBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_category(self):
        page = _page(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo"))
        from municipio.gestiona_board import parse_rows

        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertIn("/preview-document/", rows[0]["url"])

    def test_shared_reader_visits_multiple_pages_and_deduplicates(self):
        first = _page(
            _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo"),
            "?page=2",
        )
        second = _page(
            _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo")
            + _row("00000000-0000-0000-0000-000000000002", "Pleno extraordinario", "Órganos de gobierno")
        )
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["categoria"], "Órganos de gobierno")


if __name__ == "__main__":
    unittest.main()
