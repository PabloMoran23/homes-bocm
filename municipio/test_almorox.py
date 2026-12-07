"""Deterministic tests for Almorox's shared Gestiona notice reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://almorox.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">' + procedure + "</td>"
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + "</td>"
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class AlmoroxGestionaReaderTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_following_page(self):
        page_one = (
            "<table>"
            + row("11111111-1111-4111-8111-111111111111", "Lista de empleo", "Empleo Público", "Selecciones de Personal", "04/12/2026")
            + "</table><a class=\"more_results\" onclick=\"wicketAjaxGet('/board/next')\">Más</a>"
        )
        page_two = (
            "<table>"
            + row("22222222-2222-4222-8222-222222222222", "Bando de fiestas", "Bandos", "Bandos", "03/12/2026")
            + "</table>"
        )
        responses = [page_one, page_two]
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return responses.pop(0)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(item for item in result.anuncios if item["titulo"] == "Lista de empleo")
        self.assertEqual(employment["categoria"], "Empleo Público")
        self.assertEqual(employment["procedimiento"], "Selecciones de Personal")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-04")
        self.assertEqual(len(requests), 2)


if __name__ == "__main__":
    unittest.main()
