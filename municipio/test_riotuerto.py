from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.riotuerto import PLANNING_URL, parse_planning_inventory
from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Convocatoria</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<a href="/preview-document/' + document_id + '">documento</a></tr>'
    )


class RiotuertoAdapterTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_documents(self):
        page = '''<html><body>
          <a href="/preview-document/11111111-1111-4111-8111-111111111111">MODIFICACION PUNTUAL 1/2017</a>
          <a href="https://example.org/preview-document/no">external</a>
        </body></html>'''
        records = parse_planning_inventory(page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "MODIFICACION PUNTUAL 1/2017")
        self.assertEqual(records[0]["url_documento"], "https://riotuerto.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")
        self.assertIsNone(records[0].get("fecha_publicacion"))

    def test_notice_capture_includes_non_urbanism_and_follows_page(self):
        board_url = "https://riotuerto.sedelectronica.es/board/"
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("11111111-1111-4111-8111-111111111111", "Convocatoria empleo público", "Empleo", "06/12/2026")
            + '</table><div class="more_results" id="more"><a onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a></div>'
        )
        second = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("22222222-2222-4222-8222-222222222222", "Aprobación inicial de ordenanza", "Normativa", "05/12/2026")
            + '</table>'
        )
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(board_url, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(calls, [board_url, "https://riotuerto.sedelectronica.es/next-page"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["titulo"], "Convocatoria empleo público")
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(result.anuncios[1]["titulo"], "Aprobación inicial de ordenanza")
        self.assertTrue(all(row["url"].startswith("https://") for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
