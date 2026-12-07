"""Deterministic tests for Quel's configured public notice capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://quel.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-2026</td>'
        '<td class="class_folderName">Procedimiento municipal</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<a href="/preview-document/' + doc_id + '">Documento</a></tr>'
    )


class QuelGestionaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self) -> None:
        first = '<table>' + row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo público",
            "Empleo",
            "03/04/2026",
        ) + '</table>'
        result = read_board(BOARD, fetch=lambda request: first, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-04-03")
        self.assertIn("quel.sedelectronica.es", notice["url"])

    def test_follows_all_exposed_pages_and_deduplicates_rows(self) -> None:
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table>' + row(first_id, "Aprobación de presupuesto", "Hacienda", "01/02/2026")
            + '</table><a class="more_results" id="more1" '
            'href="javascript:void(0)" onclick="wicketAjaxGet(\'/next-page\')">Más</a>'
        )
        second = '<table>' + row(second_id, "Aviso de corte de agua", "Avisos", "02/02/2026") + '</table>'
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({item["categoria"] for item in result.anuncios}, {"Hacienda", "Avisos"})


if __name__ == "__main__":
    unittest.main()
