"""Deterministic tests for the Tielmes municipal Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://tielmes.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class TielmesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_parsed_without_filtering(self) -> None:
        page = (
            '<table><tbody>'
            + row("1106b0e7-6686-4752-8e4c-6c9bee662779", "16.3 Anuncio baremación", "24/11/2026")
            + "</tbody></table>"
        )
        notices = parse_rows(page, BOARD)
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["titulo"], "16.3 Anuncio baremación")
        self.assertEqual(notices[0]["fecha_publicacion"], "2026-11-24")
        self.assertEqual(
            notices[0]["url"],
            "https://tielmes.sedelectronica.es/preview-document/1106b0e7-6686-4752-8e4c-6c9bee662779",
        )

    def test_reads_all_pages_and_deduplicates_rows(self) -> None:
        first_id = "1106b0e7-6686-4752-8e4c-6c9bee662779"
        second_id = "5e236159-07de-428c-ad56-5309149bda93"
        page1 = (
            '<table>' + row(first_id, "16.3 Anuncio baremación", "24/11/2026") + '</table>'
            "<a class=\"more_results\" href=\"#\" onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>"
        )
        page2 = (
            '<table>'
            + row(first_id, "16.3 Anuncio baremación", "24/11/2026")
            + row(second_id, "15.3 Resultado de examen", "28/10/2026")
            + '</table>'
        )
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return page1 if len(calls) == 1 else page2

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["16.3 Anuncio baremación", "15.3 Resultado de examen"])


if __name__ == "__main__":
    unittest.main()
