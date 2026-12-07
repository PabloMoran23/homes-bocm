"""Deterministic tests for Nalda's shared Gestiona notice board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://nalda.sedelectronica.es/board/"


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_dateFrom">14/09/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">ver</a></td></tr>'
    )


class NaldaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_catalog_metadata(self):
        doc_id = "66b65a07-2730-48b6-9b5f-559dbcd62b9b"
        rows = parse_rows(_row(doc_id, "Bando municipal"), BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bando municipal")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-09-14")
        self.assertEqual(rows[0]["url"], "https://nalda.sedelectronica.es/preview-document/" + doc_id)

    def test_reader_follows_next_page_and_unions_rows(self):
        first_id = "66b65a07-2730-48b6-9b5f-559dbcd62b9b"
        second_id = "32438ec0-0847-432a-98fc-afd06f11370e"
        first = (
            '<div>AdvertisementBoardListPanel</div>' + _row(first_id, "Bando")
            + '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next-page\')">Más</a>'
        )
        second = '<ajax-response>' + _row(second_id, "Ordenanza") + '</ajax-response>'
        visited = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Bando", "Ordenanza"])
        self.assertEqual(len(visited), 2)


if __name__ == "__main__":
    unittest.main()
