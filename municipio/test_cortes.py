"""Deterministic checks for Cortes' shared Gestiona announcement capture."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://cortes.sedelectronica.es/board/"


def _row(doc_id: str, title: str, description: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Publicación municipal</td>
      <td class="class_boardCategory">Avisos</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class CortesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        row = _row(
            "11111111-1111-4111-8111-111111111111",
            "AVISO TASA DE BASURAS",
            "Aviso tributario del primer semestre",
            "12/11/2026",
        )
        notice = parse_rows(row, BOARD)[0]
        self.assertEqual(notice["titulo"], "AVISO TASA DE BASURAS")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-12")
        self.assertEqual(notice["categoria"], "Avisos")
        self.assertEqual(notice["url"], "https://cortes.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_collects_multiple_pages_and_stops_at_archive_end(self):
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("11111111-1111-4111-8111-111111111111", "Bando", "Fiestas", "01/11/2026")
            + '</table><div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'/next\')">Mostrar más</button></div>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row("22222222-2222-4222-8222-222222222222", "Tasa de basuras", "Aviso no urbanístico", "02/11/2026")
            + ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        requests: list[str] = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Bando", "Tasa de basuras"])


if __name__ == "__main__":
    unittest.main()
