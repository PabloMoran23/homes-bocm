"""Deterministic tests for Vilafamés's shared Gestiona board integration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://vilafames.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://vilafames.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">42/2026</td>
      <td class="class_folderName">General</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Detalle publicado</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


class VilafamesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = '<table class="AdvertisementBoardListPanel">' + _row(
            "00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Ocupació pública", "02/12/2026"
        ) + "</table>"
        result = read_board(BOARD, fetch=lambda request: html, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Ocupació pública")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")

    def test_wicket_multiple_pages_are_combined(self):
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("00000000-0000-0000-0000-000000000002", "Bando", "Edictes", "01/12/2026")
            + "</table><div id=\"pager\"><a class=\"more_results\" onclick=\"wicketAjaxGet('/next', null)\">Más</a></div>"
        )
        second = (
            '<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
            + _row("00000000-0000-0000-0000-000000000003", "Bases de ayuda", "Subvencions", "30/11/2026")
            + "</ajax-response>"
        )
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando", "Bases de ayuda"})
        self.assertEqual(len(requested), 2)


if __name__ == "__main__":
    unittest.main()
