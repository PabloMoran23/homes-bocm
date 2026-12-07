"""Parser and pagination contract tests for Puigcerdà's Gestiona board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://puigcerda.eadministracio.cat/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">'
        + title
        + '</a></td><td class="class_folderCode">7410/2026</td>'
        '<td class="class_folderName">Modificacions Pressupostàries</td>'
        '<td class="class_boardCategory">'
        + category
        + '</td><td class="class_description">Publicació municipal</td>'
        '<td class="class_dateFrom">'
        + date
        + "</td></tr>"
    )


class PuigcerdaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        html = _row(
            "ff4e1a06-663a-46ec-9f6b-f09ffa33b401",
            "ANUNCIS I EDICTES 2026-0082",
            "Anuncis",
            "27/11/2026",
        )
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "ANUNCIS I EDICTES 2026-0082")
        self.assertEqual(rows[0]["categoria"], "Anuncis")
        self.assertEqual(rows[0]["expediente"], "7410/2026")
        self.assertEqual(rows[0]["procedimiento"], "Modificacions Pressupostàries")
        self.assertEqual(rows[0]["descripcion"], "Publicació municipal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-27")
        self.assertEqual(
            rows[0]["url"],
            "https://puigcerda.eadministracio.cat/preview-document/ff4e1a06-663a-46ec-9f6b-f09ffa33b401",
        )

    def test_reader_follows_show_more_and_unions_pages(self):
        first = (
            _row("f8f63401-f8f9-4d8f-80a8-09330297e70f", "Subvenció", "Ajudes i Subvencions", "04/12/2026")
            + '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/board/page2\')">Veure’n més</a>'
        )
        second = _row(
            "ff4e1a06-663a-46ec-9f6b-f09ffa33b401",
            "ANUNCIS I EDICTES 2026-0082",
            "Anuncis",
            "27/11/2026",
        )
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {row["categoria"] for row in result.anuncios},
            {"Ajudes i Subvencions", "Anuncis"},
        )


if __name__ == "__main__":
    unittest.main()
