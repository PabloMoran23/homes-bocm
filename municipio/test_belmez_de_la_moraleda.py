"""Tests for the shared Gestiona notice reader used by Bélmez de la Moraleda."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://belmezdelamoraleda.sedelectronica.es/board/"


def _row(doc_id: str, title: str, procedure: str, category: str, date: str) -> str:
    return f"""<tr>
      <td class="class_name"><a href="https://belmezdelamoraleda.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1/2026</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de prueba</td>
      <td class="class_dateFrom">{date}</td>
    </tr>"""


class BelmezBoardPaginationTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_following_page(self) -> None:
        first = """<table>""" + _row(
            "5751bab2-fb4c-478d-b19a-e29af44dc819",
            "Edicto de presupuesto",
            "Elaboración y Aprobación del Presupuesto",
            "Presupuesto",
            "01/12/2026",
        ) + """</table><a class="more_results" id="more" onclick="wicketAjaxGet('../?page-token=2',null,null)">Mostrar más</a>"""
        second = "<table>" + _row(
            "b537f11b-f6ed-4b40-8d4b-bf5d7b34b375",
            "Lista definitiva de candidatos a jurado",
            "Elecciones",
            "Anuncios",
            "10/01/2025",
        ) + "</table>"
        responses = iter((first, second))
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        jury = next(row for row in result.anuncios if row["categoria"] == "Anuncios")
        self.assertEqual(jury["titulo"], "Lista definitiva de candidatos a jurado")
        self.assertEqual(jury["procedimiento"], "Elecciones")
        self.assertEqual(jury["fecha_publicacion"], "2025-01-10")
        self.assertTrue(jury["id"].startswith("gestiona-"))


if __name__ == "__main__":
    unittest.main()
