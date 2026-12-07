"""Deterministic tests for the Traspinedo Gestiona notice source."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://traspinedo.sedelectronica.es/board/"


def row(doc_id: str, title: str, expediente: str, category: str) -> str:
    return f'''
    <tr><td class="class_name">{title}</td>
    <td class="class_folderCode">{expediente}</td>
    <td class="class_folderName">Convocatoria</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Publicación municipal</td>
    <td class="class_dateFrom">06/12/2026</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>
    '''


class TraspinedoBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self) -> None:
        page = row(
            "1d1e2cc3-bf64-4887-b46b-9b7da91d10e5",
            "Convocatoria de empleo temporal de piscina",
            "12/2026",
            "Empleo",
        )
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo temporal de piscina")
        self.assertEqual(records[0]["categoria"], "Empleo")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(
            records[0]["url"],
            "https://traspinedo.sedelectronica.es/preview-document/1d1e2cc3-bf64-4887-b46b-9b7da91d10e5",
        )

    def test_shared_reader_collects_multiple_pages(self) -> None:
        first = (
            '<table>'
            + row("1d1e2cc3-bf64-4887-b46b-9b7da91d10e5", "Bando de empleo", "12/2026", "Empleo")
            + "</table><a class=\"more_results\" onclick=\"wicketAjaxGet('/next',null,null)\">Mostrar más</a>"
        )
        second = (
            '<table>'
            + row("2d1e2cc3-bf64-4887-b46b-9b7da91d10e5", "Ordenanza fiscal", "13/2026", "Normativa")
            + "</table>"
        )

        def fetch(request: Request) -> str:
            return first if request.full_url == BOARD else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([item["titulo"] for item in result.anuncios], ["Bando de empleo", "Ordenanza fiscal"])


if __name__ == "__main__":
    unittest.main()
