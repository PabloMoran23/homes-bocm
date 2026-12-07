from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://elprovencio.sedelectronica.es/board/"


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-' + doc_id[:4] + '</td>'
        '<td class="class_boardCategory">Aviso</td>'
        '<td class="class_dateFrom">06/12/2026</td>'
        '<td><a href="/board/preview-document/' + doc_id + '">PDF</a></td></tr>'
    )


class ElProvencioNoticeBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        doc_id = "11111111-1111-4111-8111-111111111111"
        rows = parse_rows(_row(doc_id, "Aviso de horario de la biblioteca municipal"), BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aviso de horario de la biblioteca municipal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertTrue(rows[0]["url"].startswith("https://elprovencio.sedelectronica.es/"))

    def test_reader_follows_all_exposed_pages(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        third_id = "33333333-3333-4333-8333-333333333333"
        first = '<table>' + _row(first_id, "Aviso municipal") + '</table><a class="more_results" wicketAjaxGet("/page/2")>Mostrar más</a>'
        second = '<ajax-response><component id="table">' + _row(second_id, "Convocatoria cultural") + '<a class="more_results" wicketAjaxGet("/page/3")>Mostrar más</a></component></ajax-response>'
        third = '<ajax-response><component id="table">' + _row(third_id, "Corte de agua programado") + '</component></ajax-response>'
        responses = iter((first, second, third))

        def fetch(request: Request) -> str:
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Aviso municipal", "Convocatoria cultural", "Corte de agua programado"
        ])
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
