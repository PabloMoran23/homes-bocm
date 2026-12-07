"""Deterministic tests for Sinarcas notice ingestion."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://sinarcas.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '"></a></td></tr>'
    )


def page(body: str, more_url: str | None = None) -> str:
    link = ''
    if more_url:
        link = (
            '<a id="more" class="more_results" '
            'onclick="wicketAjaxGet(\'' + more_url + '\')">Mostrar más</a>'
        )
    return '<table>' + body + '</table><div id="pager">' + link + '</div>'


class SinarcasBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_following_page(self):
        first = page(
            row("11111111-1111-4111-8111-111111111111", "Bases plaza administrativa", "Empleo Público", "18/03/2026"),
            "?wicket=page-2",
        )
        second_content = page(
            row("22222222-2222-4222-8222-222222222222", "Aprobación inicial del presupuesto", "Presupuesto", "24/11/2026")
        )
        response = (
            '<ajax-response><component id="content"><![CDATA[' + second_content + ']]></component>'
            '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
            '</ajax-response>'
        )
        seen: list[str] = []

        def fake_fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else response

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-03-18")
        self.assertEqual(result.anuncios[1]["categoria"], "Presupuesto")
        self.assertEqual(len({record["id"] for record in result.anuncios}), 2)
        self.assertEqual(len(seen), 2)


if __name__ == "__main__":
    unittest.main()
