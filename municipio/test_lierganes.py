"""Deterministic contract tests for the Liérganes Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://lierganes.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name">{title}</td>
      <td class="class_folderCode">{doc_id}</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción íntegra</td>
      <td class="class_dateFrom">02/12/2026</td>
      <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class LierganesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = "<table>" + row(
            "11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo"
        ) + "</table>"
        result = read_board(BOARD, fetch=lambda request: html, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertIn("/preview-document/11111111-1111-4111-8111-111111111111", notice["url"])

    def test_reads_all_pages_until_more_control_disappears(self):
        first = "<table>" + row(
            "11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo"
        ) + '''</table><a class="more_results" href="#" onclick="wicketAjaxGet('/next-page')">Más</a>'''
        second = "<table>" + row(
            "22222222-2222-4222-8222-222222222222", "Aprobación de ordenanza", "Normativa"
        ) + "</table>"
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["titulo"] for notice in result.anuncios}, {
            "Convocatoria de empleo", "Aprobación de ordenanza"
        })


if __name__ == "__main__":
    unittest.main()
