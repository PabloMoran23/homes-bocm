"""Deterministic tests for the Puebla de la Calzada Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://puebladelacalzada.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">22/2026</td>
    <td class="class_folderName">Procedimiento general</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción de {title}</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class PueblaDeLaCalzadaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        page = _row(
            "11111111-1111-4111-8111-111111111111",
            "Lista provisional de empleo",
            "Empleo Público",
            "04/12/2026",
        )
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Lista provisional de empleo")
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["expediente"], "22/2026")
        self.assertEqual(
            rows[0]["url"],
            BOARD.replace("/board/", "/preview-document/11111111-1111-4111-8111-111111111111"),
        )

    def test_reads_all_rows_across_show_more_pages(self):
        first = _row(
            "11111111-1111-4111-8111-111111111111",
            "Lista provisional de empleo",
            "Empleo Público",
            "04/12/2026",
        ) + '''<div class="more_results" id="id1c">
        <button onclick="wicketAjaxGet('../?x=next-page')">Mostrar más</button></div>'''
        second = _row(
            "22222222-2222-4222-8222-222222222222",
            "Aprobación inicial de ordenanza",
            "Normativa",
            "03/12/2026",
        )
        responses = iter((first, second))
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Lista provisional de empleo", "Aprobación inicial de ordenanza"
        ])
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-03")


if __name__ == "__main__":
    unittest.main()
