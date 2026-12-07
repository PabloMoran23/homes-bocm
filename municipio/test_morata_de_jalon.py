"""Deterministic tests for the Morata de Jalón Gestiona board configuration."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">03/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


def _page(row: str, more: str = "") -> str:
    return '<table>' + row + '</table>' + more


class MorataDeJalonBoardTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_with_published_metadata(self):
        page = _page(_row(
            "12345678-1234-1234-1234-123456789012",
            "Convocatoria de empleo público",
            "Empleo Público",
        ))
        rows = parse_rows(page, "https://moratadejalon.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")
        self.assertIn("/preview-document/12345678-1234-1234-1234-123456789012", rows[0]["url"])

    def test_reader_visits_next_page_and_retains_both_notices(self):
        first_id = "12345678-1234-1234-1234-123456789012"
        second_id = "22345678-1234-1234-1234-123456789012"
        more = "<a class=\"more_results\" href=\"#\" onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>"
        responses = iter([
            _page(_row(first_id, "Anuncio de empleo", "Empleo Público"), more),
            _page(_row(second_id, "Acta municipal", "Órganos de gobierno")),
        ])
        requests: list[urllib.request.Request] = []

        def fetch(request: urllib.request.Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(
            "https://moratadejalon.sedelectronica.es/board/",
            delay_s=0,
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {first_id, second_id})


if __name__ == "__main__":
    unittest.main()
