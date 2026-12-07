"""Deterministic tests for the Minas de Riotinto Gestiona notice board."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://minasderiotinto.sedelectronica.es/board/"


def _row(document_id: str, title: str, category: str, procedure: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{document_id}">{title}</a></td>'
        f'<td class="class_folderCode">{document_id}</td>'
        f'<td class="class_folderName">{procedure}</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_dateFrom">02/12/2026</td></tr>'
    )


class GestionaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_without_category_filter(self) -> None:
        employment = _row(
            "11111111-1111-4111-8111-111111111111",
            "Lista provisional de aspirantes",
            "Empleo público",
            "Selección de personal",
        )
        page = (
            '<div id="results"><table><tbody>' + employment + "</tbody></table>"
            '<div class="emptyTable"></div></div>'
        )
        result = read_board(BOARD, fetch=lambda request: page, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")
        self.assertFalse(result.truncated)

    def test_reads_multiple_pages_and_deduplicates(self) -> None:
        first_row = _row(
            "11111111-1111-4111-8111-111111111111",
            "Bando de tráfico",
            "Bandos",
            "Procedimiento Genérico",
        )
        second_row = _row(
            "22222222-2222-4222-8222-222222222222",
            "Lista provisional de aspirantes",
            "Empleo público",
            "Selección de personal",
        )
        first = (
            '<table><tbody>' + first_row + '</tbody></table>'
            '<div class="more_results" id="pager"><button '
            'onclick="wicketAjaxGet(\'/board/?wicket:interface=next\',null)">'
            'Mostrar más</button></div>'
        )
        response = (
            '<ajax-response><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component><component id="rows"><![CDATA['
            '<table><tbody>' + second_row + '</tbody></table>'
            ']]></component></ajax-response>'
        )
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else response

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {notice["categoria"] for notice in result.anuncios},
            {"Bandos", "Empleo público"},
        )
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
