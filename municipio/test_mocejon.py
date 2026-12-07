"""Deterministic tests for Mocejón's shared Gestiona notice capture."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://mocejon.sedelectronica.es/board/"


def _row(title: str, doc_id: str, procedure: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Public notice description</td>
      <td class="class_dateFrom"><span>12/03/2026</span></td>
    </tr>'''


def _more() -> str:
    return '<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'../?page-token\')">Mostrar más</button></div>'


def _ajax(row: str, pager: str) -> str:
    # Wicket encodes component markup inside the XML response.
    import html

    return '<ajax-response><component id="pager">' + html.escape(row + pager) + '</component></ajax-response>'


class MocejonNoticeBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self) -> None:
        html = '<table>' + _row(
            "Bolsa de empleo de auxiliar administrativo",
            "11111111-1111-4111-8111-111111111111",
            "Selección de Personal y Provisión de Puestos",
        ) + '</table>'
        result = read_board(BOARD, fetch=lambda request: html, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertIn("empleo", notice["titulo"].lower())
        self.assertEqual(notice["procedimiento"], "Selección de Personal y Provisión de Puestos")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-03-12")
        self.assertTrue(notice["url"].startswith("https://mocejon.sedelectronica.es/preview-document/"))

    def test_follows_wicket_pagination_and_deduplicates_rows(self) -> None:
        first = '<table>' + _row(
            "Aprobación inicial del presupuesto", "11111111-1111-4111-8111-111111111111", "Hacienda"
        ) + '</table>' + _more()
        second_row = _row(
            "Bolsa de empleo de auxiliar administrativo", "22222222-2222-4222-8222-222222222222", "Personal"
        )
        calls: list[urllib.request.Request] = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request)
            if len(calls) == 1:
                return first
            return _ajax(second_row, '<div style="display:none" id="pager"></div>')

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {notice["titulo"] for notice in result.anuncios},
            {"Aprobación inicial del presupuesto", "Bolsa de empleo de auxiliar administrativo"},
        )
        self.assertEqual(len({notice["id"] for notice in result.anuncios}), 2)
        self.assertEqual(calls[1].get_header("Wicket-ajax"), "true")


if __name__ == "__main__":
    unittest.main()
