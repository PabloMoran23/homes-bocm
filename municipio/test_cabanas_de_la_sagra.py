"""Deterministic tests for the municipal Gestiona notice source."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board

BOARD = "https://cabanasdelasagra.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str = "05/12/2026") -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">PLN/2026/6</td>
      <td class="class_folderName">Convocatoria de El Pleno</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class CabanasDeLaSagraBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_official_urls(self):
        html = row(
            "11111111-1111-4111-8111-111111111111",
            "ANUNCIO CONVOCATORIA PLENO ORDINARIO",
        )
        (notice,) = parse_rows(html, BOARD)
        self.assertIn("PLENO", notice["titulo"])
        self.assertEqual(notice["fecha_publicacion"], "2026-12-05")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Convocatoria de El Pleno")
        self.assertEqual(notice["expediente"], "PLN/2026/6")
        self.assertTrue(notice["url"].startswith("https://cabanasdelasagra.sedelectronica.es/"))
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_reader_follows_wicket_pagination_to_last_page(self):
        first = (
            '<table class="AdvertisementBoardListPanel"><tbody>'
            + row("11111111-1111-4111-8111-111111111111", "Convocatoria Junta")
            + '</tbody></table><div id="id17" class="more_results">'
            '<a onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a></div>'
        )
        second_row = row(
            "22222222-2222-4222-8222-222222222222", "Calendario de farmacia"
        )
        final = (
            '<ajax-response><component id="id11"><![CDATA[<tbody>'
            + second_row
            + '</tbody>]]></component><component id="id17"><![CDATA['
            '<div id="id17" style="display:none"></div>]]></component></ajax-response>'
        )
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else final

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertTrue(requests[1].endswith("/next-page"))


if __name__ == "__main__":
    unittest.main()
