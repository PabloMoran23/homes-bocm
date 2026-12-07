"""Regression coverage for the shared Gestiona reader used by Navahermosa."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://navahermosa.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, description: str, date: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">Procedimiento municipal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _page(row: str, more_url: str | None = None) -> str:
    more = (
        f'<div class="more_results"><button onclick="wicketAjaxGet(\'{more_url}\',null,null)">Mostrar más</button></div>'
        if more_url
        else ""
    )
    return f'<table><tbody>{row}</tbody></table>{more}'


class NavahermosaGestionaTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self):
        pages = [
            _page(
                _row("11111111-1111-1111-1111-111111111111", "Bases de empleo", "Empleo Público", "Convocatoria de una plaza", "02/12/2026"),
                "../?x=page-two",
            ),
            _page(
                _row("22222222-2222-2222-2222-222222222222", "Licitación suministro", "Contratación", "Suministro de material", "01/12/2026"),
                "../?x=page-three",
            ),
            _page(
                _row("33333333-3333-3333-3333-333333333333", "Bando de fiestas", "Anuncios", "Aviso municipal", "30/11/2026")
            ),
        ]
        requested: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return pages[len(requested) - 1]

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(requested), 3)
        self.assertEqual(
            {row["titulo"] for row in result.anuncios},
            {"Bases de empleo", "Licitación suministro", "Bando de fiestas"},
        )
        self.assertIn("Contratación", {row["categoria"] for row in result.anuncios})
        self.assertEqual(
            {row["fecha_publicacion"] for row in result.anuncios},
            {"2026-12-02", "2026-12-01", "2026-11-30"},
        )


if __name__ == "__main__":
    unittest.main()
