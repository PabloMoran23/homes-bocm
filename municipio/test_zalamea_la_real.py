"""Deterministic tests for Zalamea la Real's Gestiona announcement capture."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://zalamealareal.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="https://zalamealareal.sedelectronica.es/preview-document/{doc_id}"
      title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class ZalameaLaRealGestionaTests(unittest.TestCase):
    def test_reads_non_urbanism_notice(self):
        page = "<table>" + _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de Junta de Gobierno",
            "Órganos de gobierno",
            "01/12/2026",
        ) + "</table>"
        result = read_board(BOARD, fetch=lambda request: page, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de Junta de Gobierno")
        self.assertEqual(notice["categoria"], "Órganos de gobierno")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertIn("/preview-document/11111111-1111-4111-8111-111111111111", notice["url"])

    def test_reads_all_wicket_pages_when_more_results_exist(self):
        first = (
            '<div id="pager"><a class="more_results" '
            'onclick="wicketAjaxGet(\'../?page-token=2\',null,null)">Más</a></div>'
            "<table>" + _row(
                "11111111-1111-4111-8111-111111111111", "Ordenanza", "Normativa", "01/12/2026"
            ) + "</table>"
        )
        second = "<table>" + _row(
            "22222222-2222-4222-8222-222222222222", "Bolsa de empleo", "Empleo", "30/11/2026"
        ) + "</table>"
        requested = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Ordenanza", "Bolsa de empleo"])


if __name__ == "__main__":
    unittest.main()
