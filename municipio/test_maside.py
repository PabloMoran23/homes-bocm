"""Maside notice-board parser checks using the shared Gestiona contract."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://maside.sedelectronica.gal/board/"


def row(doc_id: str, title: str, procedure: str, category: str, date: str) -> str:
    return f"""<tr>
      <td class="class_name"><a href="https://maside.sedelectronica.gal/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title} description</td>
      <td class="class_dateFrom">{date}</td>
    </tr>"""


class MasideNoticeParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_catalog_metadata_and_stable_id(self) -> None:
        html = row(
            "11111111-1111-4111-8111-111111111111",
            "Bolsa de emprego temporal",
            "Selección de Persoal",
            "Emprego público",
            "14/05/2026",
        )
        first = parse_rows(html, BOARD)
        second = parse_rows(html, BOARD)

        self.assertEqual(len(first), 1)
        self.assertEqual(first[0]["id"], second[0]["id"])
        self.assertEqual(first[0]["titulo"], "Bolsa de emprego temporal")
        self.assertEqual(first[0]["procedimiento"], "Selección de Persoal")
        self.assertEqual(first[0]["categoria"], "Emprego público")
        self.assertEqual(first[0]["fecha_publicacion"], "2026-05-14")
        self.assertEqual(first[0]["expediente"], "EXP-1")

    def test_shared_reader_deduplicates_and_follows_another_page(self) -> None:
        first_row = row(
            "22222222-2222-4222-8222-222222222222",
            "Convocatoria de empleo",
            "Selección de Persoal",
            "Emprego público",
            "01/06/2026",
        )
        second_row = row(
            "33333333-3333-4333-8333-333333333333",
            "Aprobación inicial del plan",
            "Planeamento urbanístico",
            "Urbanismo",
            "02/06/2026",
        )
        first_page = (
            first_row
            + '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Más</a>'
        )
        second_page = (
            '<ajax-response><component id="page"><![CDATA['
            + second_row
            + ']]></component></ajax-response>'
        )
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first_page if len(requests) == 1 else second_page

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Emprego público")
        self.assertEqual(result.anuncios[1]["procedimiento"], "Planeamento urbanístico")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-06-02")


if __name__ == "__main__":
    unittest.main()
