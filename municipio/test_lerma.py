"""Deterministic parser coverage for Lerma's shared Gestiona notice board."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://lerma.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str, expediente: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="https://lerma.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode"><span>{expediente}</span></td>
      <td class="class_folderName"><span>Procedimiento Genérico</span></td>
      <td class="class_boardCategory"><span>{category}</span></td>
      <td class="class_description"><span>{title}</span></td>
      <td class="class_dateFrom"><span>{date}</span></td>
    </tr>'''


def page(rows: str, more: str = "") -> str:
    return '<table class="AdvertisementBoardListPanel"><tbody>' + rows + '</tbody></table>' + more


class LermaBoardParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        html = page(row(
            "11111111-1111-4111-8111-111111111111",
            "BOLSA DE EMPLEO DE OPERARIO",
            "Empleo público",
            "06/11/2026",
            "12/2026",
        ))
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "BOLSA DE EMPLEO DE OPERARIO")
        self.assertEqual(records[0]["categoria"], "Empleo público")
        self.assertEqual(records[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-11-06")
        self.assertEqual(records[0]["expediente"], "12/2026")
        self.assertEqual(records[0]["url"], "https://lerma.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reads_all_pages_and_deduplicates(self):
        first_id = "22222222-2222-4222-8222-222222222222"
        second_id = "33333333-3333-4333-8333-333333333333"
        next_url = "https://lerma.sedelectronica.es/board/?ajax=next"
        first = page(
            row(first_id, "BANDO DE CIRCULACIÓN", "Bandos", "01/11/2026", "1/2026"),
            '<a class="more_results" onclick="wicketAjaxGet(\'/board/?ajax=next\')">Más</a>',
        )
        second = '<ajax-response>' + row(
            second_id, "BOLSA DE EMPLEO", "Empleo público", "02/11/2026", "2/2026"
        ) + '</ajax-response>'
        calls = []

        def fake_fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[1], next_url)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r["documento_id"] for r in result.anuncios], [first_id, second_id])
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-11-02")


if __name__ == "__main__":
    unittest.main()
