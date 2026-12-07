"""Deterministic tests for the Vélez de Benaudalla municipal board config."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://velezdebenaudalla.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento municipal</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class VelezBoardTests(unittest.TestCase):
    def test_parse_non_urbanism_notice_preserves_source_fields(self):
        html = row("11111111-1111-4111-8111-111111111111", "Oferta de empleo público", "Empleo Público", "04/12/2026")
        notices = parse_rows(html, BOARD)
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["titulo"], "Oferta de empleo público")
        self.assertEqual(notices[0]["categoria"], "Empleo Público")
        self.assertEqual(notices[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(notices[0]["expediente"], "EXP-1")
        self.assertEqual(notices[0]["url"], "https://velezdebenaudalla.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_follows_pagination_and_unions_all_categories(self):
        doc1 = "11111111-1111-4111-8111-111111111111"
        doc2 = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table>' + row(doc1, "Oferta de empleo público", "Empleo Público", "04/12/2026") + '</table>'
            '<a class="more_results" id="more" href="javascript:wicketAjaxGet(\'../?page-token\')">Mostrar más</a>'
        )
        second = '<table>' + row(doc2, "Aprobación de ordenanza", "Anuncios", "03/12/2026") + '</table>'
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["titulo"] for notice in result.anuncios}, {
            "Oferta de empleo público", "Aprobación de ordenanza"
        })
        self.assertEqual({notice["categoria"] for notice in result.anuncios}, {"Empleo Público", "Anuncios"})


if __name__ == "__main__":
    unittest.main()
