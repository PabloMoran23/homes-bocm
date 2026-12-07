"""Deterministic checks for Beniarjó's shared Gestiona notice reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://beniarjo.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://beniarjo.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento</td>
      <td class="class_boardCategory">Anuncis</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class BeniarjoNoticeReaderTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '<table>' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo público",
            "09/09/2026",
        ) + "</table>"
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return page

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Anuncis")
        self.assertEqual(notice["procedimiento"], "Procedimiento")
        self.assertEqual(notice["fecha_publicacion"], "2026-09-09")
        self.assertEqual(len(calls), 1)

    def test_reads_all_pages_and_deduplicates_rows(self):
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "Aviso", "01/10/2026")
            + "</table><a class=\"more_results\" onclick=\"wicketAjaxGet('/next', null)\">Mostrar más</a>"
        )
        second = '<table>' + _row(
            "22222222-2222-4222-8222-222222222222", "Subvención deportiva", "02/10/2026"
        ) + _row("11111111-1111-4111-8111-111111111111", "Aviso", "01/10/2026") + "</table>"
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-10-02")


if __name__ == "__main__":
    unittest.main()
