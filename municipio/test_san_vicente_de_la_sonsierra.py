"""Deterministic checks for the San Vicente de la Sonsierra notice adapter."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://sanvicentedelasonsierra.sedelectronica.es/board/"


def _row(document_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + document_id + '">' + title + '</a></td>'
        '<td class="class_folderCode">23/2026</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">06/12/2026</td></tr>'
    )


class GestionaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_stable_source_id(self):
        doc_id = "a1234567-f7cc-4d21-a7b5-e0ca9903029a"
        page = "<table>" + _row(doc_id, "CONVOCATORIA JUNTA") + "</table>"
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        notice = rows[0]
        self.assertEqual(notice["id"], parse_rows(page, BOARD)[0]["id"])
        self.assertIn("sanvicentedelasonsierra.sedelectronica.es", notice["id"] + notice["sede"])
        self.assertEqual(notice["url"], "https://sanvicentedelasonsierra.sedelectronica.es/preview-document/" + doc_id)
        self.assertEqual(notice["titulo"], "CONVOCATORIA JUNTA")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-06")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")

    def test_reads_next_wicket_page_and_returns_union(self):
        first = (
            '<table>' + _row("a1234567-f7cc-4d21-a7b5-e0ca9903029a", "AVISO UNO") +
            '</table><a class="more_results" onclick="wicketAjaxGet(\'../?more=2\')">Mostrar más</a>'
        )
        second = '<table>' + _row("b1234567-f7cc-4d21-a7b5-e0ca9903029a", "AVISO DOS") + '</table>'
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("AVISO DOS", [notice["titulo"] for notice in result.anuncios])
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
