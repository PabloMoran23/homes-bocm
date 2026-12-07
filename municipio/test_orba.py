"""Deterministic parser and pagination checks for Orba's Gestiona board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://orba.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name" data-label="Document">
      <a href="https://orba.sedelectronica.es/preview-document/{doc_id}"
       title="{title}">{title}</a></td>
      <td class="class_folderCode">21/2026</td>
      <td class="class_folderName">Padró Municipal d'Habitants</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">{date}</td></tr>'''


class OrbaGestionaTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = _row(
            "11111111-1111-4111-8111-111111111111",
            "EDICTO AL PADRÓN MUNICIPAL",
            "Padró",
            "06/12/2026",
        )
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Padró")
        self.assertEqual(rows[0]["procedimiento"], "Padró Municipal d'Habitants")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(rows[0]["url"], BOARD.replace("/board/", "/preview-document/11111111-1111-4111-8111-111111111111"))

    def test_reader_follows_multiple_pages_and_deduplicates(self):
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("11111111-1111-4111-8111-111111111111", "EDICTO PADRÓN", "Padró", "06/12/2026")
            + '</table><div class="more_results"><a onclick="wicketAjaxGet(\'../?page=2\')">Más</a></div>'
        )
        second_row = _row(
            "22222222-2222-4222-8222-222222222222", "ACTA DE SELECCIÓN", "Ocupació pública", "05/12/2026"
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + second_row
            + '<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        responses = iter((first, second))
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Padró", "Ocupació pública"})


if __name__ == "__main__":
    unittest.main()
