"""Deterministic checks for Palma de Gandía's shared Gestiona board capture."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://palmadegandia.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Publicación municipal</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class PalmaDeGandiaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self) -> None:
        page = (
            '<table><tbody>'
            + _row("93e4d103-9dfa-43f8-b5ca-4195b942ce39", "Exposición pública del censo electoral", "Anuncis", "08/10/2026")
            + "</tbody></table>"
        )
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Exposición pública del censo electoral")
        self.assertEqual(rows[0]["categoria"], "Anuncis")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-08")
        self.assertEqual(rows[0]["url"], "https://palmadegandia.sedelectronica.es/preview-document/93e4d103-9dfa-43f8-b5ca-4195b942ce39")
        self.assertTrue(rows[0]["id"].startswith("gestiona-"))

    def test_shared_reader_visits_second_page(self) -> None:
        first = (
            '<table><tbody>' + _row("11111111-1111-4111-8111-111111111111", "Bando", "Anuncis", "01/02/2025")
            + '</tbody></table><div id="pager"><a class="more_results" href="#" '
            + "onclick=\"wicketAjaxGet('/next-page')\">Més publicacions</a></div>"
        )
        second = (
            '<ajax-response><component id="rows">'
            + _row("22222222-2222-4222-8222-222222222222", "Bolsa de empleo", "Ocupació pública", "03/04/2025").replace("&", "&amp;")
            + '</component><component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
            + "</component></ajax-response>"
        )
        requested: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(requested, [BOARD, "https://palmadegandia.sedelectronica.es/next-page"])


if __name__ == "__main__":
    unittest.main()
