"""Deterministic tests for the shared Cumbres Mayores Gestiona board path."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://cumbresmayores.sedelectronica.es/board/"


def _row(doc_id: str, title: str, description: str = "") -> str:
    return (
        '<tr><td class="class_name"><a href="'
        f"{BOARD}preview-document/{doc_id}"
        f'" title="{title}">{title}</a></td>'
        f'<td class="class_description">{description}</td></tr>'
    )


class CumbresMayoresBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice(self) -> None:
        html = "<table>" + _row(
            "11111111-1111-4111-8111-111111111111",
            "ANUNCIO OFERTA DE EMPLEO PÚBLICO 2026",
            "Oferta de empleo",
        ) + "</table>"
        result = read_board(
            BOARD,
            fetch=lambda request: html,
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "ANUNCIO OFERTA DE EMPLEO PÚBLICO 2026")
        self.assertEqual(result.anuncios[0]["descripcion"], "Oferta de empleo")
        self.assertFalse(result.truncated)

    def test_reads_multiple_pages(self) -> None:
        first = (
            "<table>"
            + _row("11111111-1111-4111-8111-111111111111", "Bando de prueba")
            + "</table>"
            '<a class="more_results" onclick="wicketAjaxGet(\'../?page-token\')">Más</a>'
        )
        second = (
            "<ajax-response><component id=\"rows\"><![CDATA[<table>"
            + _row("22222222-2222-4222-8222-222222222222", "Resolución de empleo")
            + "</table>]]></component></ajax-response>"
        )
        responses = iter((first, second))
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {row["titulo"] for row in result.anuncios},
            {"Bando de prueba", "Resolución de empleo"},
        )
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
