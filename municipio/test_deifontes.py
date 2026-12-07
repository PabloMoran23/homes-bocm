"""Deterministic parser and pagination tests for Deifontes notices."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://ayuntamientodeifontes.sedelectronica.es/board/"


def row(doc_id: str, title: str, *, more: str = "") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://ayuntamientodeifontes.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Selecciones de Personal</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Bases de selección</td>
      <td class="class_dateFrom">01/12/2026</td>
    </tr>{more}'''


class DeifontesNoticeTests(unittest.TestCase):
    def test_non_urbanism_employment_notice_is_retained(self):
        doc_id = "7566ce52-7aac-444c-bf66-dfee7c65dc9b"
        html = "<table>" + row(doc_id, "BASES SELECCION OPERARIO/A") + "</table>"
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["documento_id"], doc_id)
        self.assertEqual(records[0]["titulo"], "BASES SELECCION OPERARIO/A")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["procedimiento"], "Selecciones de Personal")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-01")

    def test_wicket_pagination_collects_next_page(self):
        first_id = "7566ce52-7aac-444c-bf66-dfee7c65dc9b"
        second_id = "f4ec7cdc-74ff-417a-9b24-f767f2336fae"
        next_url = "../?x=page-two"
        first = (
            '<table>' + row(first_id, "BASES SELECCION OPERARIO/A") + '</table>'
            '<a class="more_results" onclick="wicketAjaxGet(\'../?x=page-two\')">Más publicaciones</a>'
        )
        second = '<table>' + row(second_id, "VACANTE JUEZ DE PAZ") + '</table>'
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({a["documento_id"] for a in result.anuncios}, {first_id, second_id})
        self.assertEqual(calls[1], "https://ayuntamientodeifontes.sedelectronica.es/?x=page-two")


if __name__ == "__main__":
    unittest.main()
