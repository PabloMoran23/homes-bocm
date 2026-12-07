"""Deterministic tests for the Ibeas de Juarros notice-board configuration."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://ibeasdejuarros.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://ibeasdejuarros.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class IbeasNoticeBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_metadata(self) -> None:
        html = "<table>" + row(
            "fa6b9d86-60aa-4305-9471-ef80c3aacee2",
            "Convocatoria pública para Juez de Paz",
            "Anuncios",
            "18/11/2026",
        ) + "</table>"
        result = read_board(BOARD, fetch=lambda request: html, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria pública para Juez de Paz")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-18")
        self.assertEqual(notice["expediente"], "EXP-1")
        self.assertTrue(notice["id"].startswith("gestiona-"))
        self.assertFalse(result.truncated)

    def test_reads_all_pages_and_deduplicates_rows(self) -> None:
        first_row = row("fa6b9d86-60aa-4305-9471-ef80c3aacee2", "Aviso municipal", "Anuncios", "18/11/2026")
        second_row = row("1cf299e5-e100-4900-a5a1-0e05d664a0d1", "Reglamento municipal", "Normativa", "17/11/2026")
        first_page = f'''<table>{first_row}</table>
          <a class="more_results" href="#" onclick="wicketAjaxGet('../?page=2',null,null)">Mostrar más</a>'''
        second_page = f"<table>{first_row}{second_row}</table>"
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first_page if len(requested) == 1 else second_page

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({notice["titulo"] for notice in result.anuncios}, {"Aviso municipal", "Reglamento municipal"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
