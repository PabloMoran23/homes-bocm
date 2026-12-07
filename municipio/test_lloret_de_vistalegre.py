"""Deterministic contract tests for the Lloret Gestiona board adapter."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.lloret_de_vistalegre import LloretDeVistalegreAdapter
from municipio.gestiona_board import read_board


BOARD = "https://lloretdevistalegre.sedelectronica.es/board/"


def _row(doc_id: str, title: str, expediente: str, procedure: str, category: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicació municipal</td>
      <td class="class_dateFrom">07/12/2026</td>
    </tr>'''


class LloretBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self):
        page = '<table class="AdvertisementBoardListPanel">' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatòria de borsa de treball", "12/2026", "Selecció de personal", "Anuncis",
        ) + "</table>"

        def fetch(request: Request) -> str:
            return page

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatòria de borsa de treball")
        self.assertEqual(notice["procedimiento"], "Selecció de personal")
        self.assertEqual(notice["categoria"], "Anuncis")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-07")
        self.assertEqual(notice["url"], "https://lloretdevistalegre.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reads_all_pages_and_deduplicates_repeated_rows(self):
        first = '<table class="AdvertisementBoardListPanel">' + _row(
            "11111111-1111-4111-8111-111111111111", "Edicte de subvenció", "1/2026", "Subvencions", "Anuncis"
        ) + '''</table><a class="more_results" href="#" onclick="wicketAjaxGet('/next-page')">Més publicacions</a>'''
        second = '<table class="AdvertisementBoardListPanel">' + _row(
            "11111111-1111-4111-8111-111111111111", "Edicte de subvenció", "1/2026", "Subvencions", "Anuncis"
        ) + _row(
            "22222222-2222-4222-8222-222222222222", "Aprovació d'un padró fiscal", "2/2026", "Gestió tributària", "Anuncis"
        ) + "</table>"
        responses = iter((first, second))
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {notice["documento_id"] for notice in result.anuncios},
            {"11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"},
        )

    def test_adapter_delegates_to_shared_reader(self):
        adapter = LloretDeVistalegreAdapter("lloret-de-vistalegre")
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
