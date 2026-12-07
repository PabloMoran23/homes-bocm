"""Deterministic tests for the Sallent de Gállego Gestiona capture setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://sallentdegallego.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str = "Empleo Público") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Selecciones de Personal</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">04/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '"></a></tr>'
    )


class SallentBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_official_metadata(self):
        doc_id = "de1331ca-7066-44ed-9594-59e4f6019ec3"
        rows = parse_rows(_row(doc_id, "Acta de selección", "Empleo Público"), BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["expediente"], "EXP-1")
        self.assertEqual(rows[0]["url"], "https://sallentdegallego.sedelectronica.es/preview-document/" + doc_id)

    def test_reader_follows_pagination_and_keeps_union(self):
        first_id = "de1331ca-7066-44ed-9594-59e4f6019ec3"
        second_id = "a3bbe403-f9bb-4347-b520-d390cfb3bd04"
        first = (
            '<table><tbody>' + _row(first_id, "Primero") + '</tbody></table>'
            "<a class=\"more_results\" href=\"#\" onclick=\"wicketAjaxGet('/next')\">Más</a>"
        )
        second = '<ajax-response>' + _row(second_id, "Segundo", "Anuncios") + '</ajax-response>'
        seen = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(BOARD, max_clicks=1, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {first_id, second_id})
        self.assertFalse(result.truncated)  # The second response had no further page link.


if __name__ == "__main__":
    unittest.main()
