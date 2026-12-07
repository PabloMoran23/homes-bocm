"""Deterministic parser coverage for the Humanes Gestiona notice board."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://humanes.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="https://humanes.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">H-7/2026</td>
      <td class="class_folderName">Tablón municipal</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Publicación de acta de escrutinio</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _page(row: str, more: bool) -> str:
    button = (
        '<div class="more_results" id="pager"><button '
        'onclick="wicketAjaxGet(\'../?x=next\')">Mostrar más</button></div>'
        if more else ""
    )
    return f'<table class="AdvertisementBoardListPanel">{row}</table>{button}'


class HumanesNoticeParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self) -> None:
        page = _page(_row("11111111-1111-4111-8111-111111111111", "ACTA ESCRUTINIO", "30/11/2026"), False)
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        notice = rows[0]
        self.assertEqual(notice["titulo"], "ACTA ESCRUTINIO")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-30")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Tablón municipal")
        self.assertEqual(notice["expediente"], "H-7/2026")
        self.assertEqual(notice["descripcion"], "Publicación de acta de escrutinio")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_reads_more_than_one_page_and_deduplicates(self) -> None:
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = _page(_row(first_id, "ACTA ESCRUTINIO", "30/11/2026"), True)
        second = (
            '<ajax-response><component id="table"><![CDATA['
            + _page(
                _row(first_id, "ACTA ESCRUTINIO", "30/11/2026")
                + _row(second_id, "BANDO DE ALCALDÍA", "01/12/2026"),
                False,
            )
            + ']]></component></ajax-response>'
        )
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-01")


if __name__ == "__main__":
    unittest.main()
