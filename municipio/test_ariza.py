"""Deterministic Ariza adapter and shared Gestiona board contract tests."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.ariza import PGOU_DRAWING, parse_projects
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://ariza.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">001/2026</td>
      <td class="class_folderName">Procedimiento de prueba</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class ArizaAdapterTests(unittest.TestCase):
    def test_published_pgou_requires_official_link(self) -> None:
        page = f'<h1>Área de Urbanismo</h1><a href="{PGOU_DRAWING}">O-1-PGOU Ariza Estructura 2016</a>'
        result = parse_projects(page)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["codigo_ine"], "50034")
        self.assertEqual(result[0]["url_documento"], PGOU_DRAWING)
        self.assertIsNone(result[0]["fecha_publicacion"])
        with self.assertRaises(ValueError):
            parse_projects("<h1>Área de Urbanismo</h1>")

    def test_shared_reader_keeps_non_urbanism_notice_and_paginates(self) -> None:
        board_url = "https://ariza.sedelectronica.es/board/"
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = f'''<table>{_row(first_id, "Anuncio de presupuesto", "Presupuesto", "20/11/2026")}</table>
          <a class="more_results" onclick="wicketAjaxGet('/next',null,null)">Mostrar más</a>'''
        second = f'<table>{_row(second_id, "Anuncio de empleo", "Empleo", "21/11/2026")}</table>'
        requests: list[str] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(board_url, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Presupuesto")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-20")
        self.assertEqual(result.anuncios[1]["categoria"], "Empleo")


if __name__ == "__main__":
    unittest.main()
