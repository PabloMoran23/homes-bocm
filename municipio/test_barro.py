"""Deterministic tests for Barro's shared Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">12/2026</td>
      <td class="class_folderName">Anuncios municipais</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class BarroBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_follows_more_page(self) -> None:
        board_url = "https://barro.sedelectronica.gal/board/"
        first = f'''<table>
          {_row("11111111-1111-4111-8111-111111111111", "Bases do concurso de Nadal", "Anuncios", "01/12/2026")}
        </table><div class="more_results" id="pager">
          <button onclick="wicketAjaxGet('/next-page')">Máis</button></div>'''
        second = f'''<table>
          {_row("22222222-2222-4222-8222-222222222222", "Aprobación do PXOM", "Urbanismo", "02/12/2026")}
        </table>'''
        responses = iter((first, second))
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(board_url, delay_s=0, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        non_urbanism = next(row for row in result.anuncios if row["categoria"] == "Anuncios")
        self.assertEqual(non_urbanism["titulo"], "Bases do concurso de Nadal")
        self.assertEqual(non_urbanism["fecha_publicacion"], "2026-12-01")
        self.assertEqual(non_urbanism["expediente"], "12/2026")


if __name__ == "__main__":
    unittest.main()
