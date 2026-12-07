"""Deterministic tests for Macastre's notice capture configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://macastre.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td>
      <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class MacastreNoticeTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_following_page(self):
        first = (
            '<table id="AdvertisementBoardListPanel">'
            + _row("11111111-1111-4111-8111-111111111111", "Convocatoria de subvenciones", "Subvenciones", "02/12/2026")
            + '</table><a class="more_results" id="pager" href="javascript:wicketAjaxGet(\'/more?page=1\')">Mostrar más</a>'
        )
        second = (
            '<ajax-response><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component><component id="rows"><![CDATA['
            + _row("22222222-2222-4222-8222-222222222222", "Bando de alcaldía", "Anuncios", "03/12/2026")
            + ']]></component></ajax-response>'
        )
        responses = iter((first, second))
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        grant = next(row for row in result.anuncios if row["titulo"] == "Convocatoria de subvenciones")
        self.assertEqual(grant["categoria"], "Subvenciones")
        self.assertEqual(grant["fecha_publicacion"], "2026-12-02")
        self.assertEqual(
            grant["url"],
            "https://macastre.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111",
        )
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-03")


if __name__ == "__main__":
    unittest.main()
