"""Deterministic tests for Utrillas notice and planning capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.utrillas import BOARD_URL, UtrillasAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, day: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Tablón</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{day}</td></tr>'''


class UtrillasNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = _row("11111111-1111-1111-1111-111111111111", "Convocatoria de empleo público", "Empleo", "02/12/2026")
        result = read_board(BOARD_URL, fetch=lambda request: page, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertTrue(notice["url"].startswith("https://utrillas.sedelectronica.es/preview-document/"))

    def test_reads_second_page_and_deduplicates(self):
        first = (_row("11111111-1111-1111-1111-111111111111", "Anuncio de padrón", "Padrón", "01/12/2026")
                 + "<a class=\"more_results\">wicketAjaxGet('/board/page2')</a>")
        second = _row("22222222-2222-2222-2222-222222222222", "Bando de fiestas", "Avisos", "02/12/2026")
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD_URL, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Anuncio de padrón", "Bando de fiestas"])
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-02")

    def test_planning_record_uses_official_links_without_invented_dates(self):
        record = UtrillasAyuntamientoAdapter._planning_record()
        self.assertEqual(record["codigo_ine"], "44238")
        self.assertIsNone(record["fecha_publicacion"])
        self.assertTrue(record["url_documento"].startswith("https://idearagon.aragon.es/"))


if __name__ == "__main__":
    unittest.main()

