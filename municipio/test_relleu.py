"""Deterministic tests for the Relleu Gestiona board configuration."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://relleu.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://relleu.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento general</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class RelleuBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self) -> None:
        html = row(
            "8a8047dc-98de-4ad3-9eb3-055a72fb21b8",
            "Convocatoria de empleo público",
            "Anuncios",
            "09/12/2025",
        )
        (notice,) = parse_rows(html, BOARD)
        self.assertIn("empleo público", notice["titulo"])
        self.assertEqual("Anuncios", notice["categoria"])
        self.assertEqual("2025-12-09", notice["fecha_publicacion"])
        self.assertTrue(notice["url"].startswith("https://relleu.sedelectronica.es/preview-document/"))

    def test_reader_follows_multiple_pages_and_deduplicates(self) -> None:
        first_id = "8a8047dc-98de-4ad3-9eb3-055a72fb21b8"
        second_id = "e09d14cb-e3f1-4274-965e-9af89498bd34"
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + row(first_id, "Notice one", "Anuncios", "01/02/2026")
            + "<a class=\"more_results\" onclick=\"wicketAjaxGet('/page-two', null)\">Más publicaciones</a>"
            + "</table>"
        )
        second = (
            '<table class="AdvertisementBoardListPanel">'
            + row(first_id, "Notice one", "Anuncios", "01/02/2026")
            + row(second_id, "Notice two", "Presupuesto", "03/02/2026")
            + "</table>"
        )
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual(2, len(result.anuncios))
        self.assertIn("https://relleu.sedelectronica.es/page-two", calls)
        self.assertEqual({first_id, second_id}, {a["documento_id"] for a in result.anuncios})


if __name__ == "__main__":
    unittest.main()
