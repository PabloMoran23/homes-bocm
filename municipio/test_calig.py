from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.calig import CaligAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://calig.sedelectronica.es/board/"


def _row(doc_id: str, title: str, description: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://calig.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class CaligBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        html = '<table class="AdvertisementBoardListPanel">' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo",
            "Bases de la convocatoria para una plaza",
            "Empleo público",
            "02/12/2026",
        ) + "</table>"
        from municipio.gestiona_board import parse_rows

        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")

    def test_multiple_pages_are_combined(self):
        first = '''<table class="AdvertisementBoardListPanel">''' + _row(
            "11111111-1111-4111-8111-111111111111", "Bando", "Aviso vecinal", "Anuncios", "01/12/2026"
        ) + '''</table><a class="more_results" href="?page=next" onclick="wicketAjaxGet('/next')">Más</a>'''
        second = '<table>' + _row(
            "22222222-2222-4222-8222-222222222222", "Subvenciones", "Ayudas municipales", "Subvenciones", "30/11/2026"
        ) + "</table>"
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Subvenciones")

    def test_adapter_delegates_to_shared_reader(self):
        adapter = CaligAyuntamientoAdapter("calig", base_url="https://calig.sedelectronica.es")
        self.assertEqual(adapter.base_url, "https://calig.sedelectronica.es")


if __name__ == "__main__":
    unittest.main()
