"""Deterministic parser coverage for the Trigueros Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://trigueros.sedelectronica.es/board/"


def _row(document_id: str, title: str, expediente: str = "12/2026") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://trigueros.sedelectronica.es/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Disposiciones Normativas</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">02/12/2026</td>
    </tr>'''


def _page(row: str, more_url: str | None = None) -> str:
    more = ""
    if more_url:
        more = f'''<a class="more_results" onclick="wicketAjaxGet('{more_url}',null,null)">Más</a>'''
    return f'<table class="AdvertisementBoardListPanel">{row}</table>{more}'


class TriguerosBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_official_metadata(self):
        page = _page(_row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo público"))
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        notice = rows[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["procedimiento"], "Disposiciones Normativas")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["expediente"], "12/2026")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(notice["url"], "https://trigueros.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_visits_all_pages_and_deduplicates(self):
        first_url = "https://trigueros.sedelectronica.es/?x=page-two"
        first = _page(_row("11111111-1111-4111-8111-111111111111", "Bando de fiestas"), first_url)
        second = '<ajax-response>' + _page(_row("22222222-2222-4222-8222-222222222222", "Aprobación de presupuesto", "13/2026")) + '</ajax-response>'
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _delay: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando de fiestas", "Aprobación de presupuesto"})


if __name__ == "__main__":
    unittest.main()
