from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, date: str = "") -> str:
    date_cell = (
        f'<td class="class_dateFrom"><span>{date}</span></td>' if date else ""
    )
    return (
        '<tr><td class="class_name"><a href="'
        f'../preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Descripción</td>'
        f"{date_cell}</tr>"
    )


class JimenaBoardReaderTests(unittest.TestCase):
    board = "https://jimena.sedelectronica.es/board/"

    def test_keeps_non_urbanism_notice_and_explicit_metadata(self):
        page = (
            "<table><tbody>"
            + _row(
                "11111111-1111-4111-8111-111111111111",
                "Convocatoria de empleo público",
                "18/11/2026",
            )
            + "</tbody></table>"
        )
        result = read_board(self.board, delay_s=0, fetch=lambda request: page)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-18")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertTrue(notice["url"].startswith("https://jimena.sedelectronica.es/preview-document/"))

    def test_follows_pagination_and_unions_all_rows(self):
        first = (
            '<table><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo")
            + '</tbody></table><div class="more_results" id="page1">'
            "<a onclick=\"wicketAjaxGet('../?page=2')\">Mostrar más</a></div>"
        )
        second = (
            "<table><tbody>"
            + _row("22222222-2222-4222-8222-222222222222", "Aprobación de ordenanza")
            + "</tbody></table>"
        )
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(self.board, delay_s=0, fetch=fetch)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(
            {notice["titulo"] for notice in result.anuncios},
            {"Convocatoria de empleo", "Aprobación de ordenanza"},
        )


if __name__ == "__main__":
    unittest.main()
