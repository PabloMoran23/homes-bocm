"""Deterministic contract tests for the La Zarza Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://aytolazarza.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{date}</td>
      <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class LaZarzaBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_with_documented_metadata(self):
        page = _row(
            "11111111-1111-4111-8111-111111111111",
            "RELACIÓN DEFINITIVA DE PERSONAS PRESELECCIONADAS",
            "27/11/2026",
        )
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "RELACIÓN DEFINITIVA DE PERSONAS PRESELECCIONADAS")
        self.assertEqual(row["fecha_publicacion"], "2026-11-27")
        self.assertEqual(row["expediente"], "EXP/1")
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(
            row["url"],
            "https://aytolazarza.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111",
        )

    def test_reads_rows_across_wicket_pages(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (
            '<div id="records">' + _row(first_id, "ANUNCIO DE EMPLEO", "01/12/2026") + '</div>'
            "<a id=\"pager\" class=\"more_results\" onclick=\"wicketAjaxGet('/next')\">Más</a>"
        )
        second = (
            '<ajax-response>'
            '<component id="records"><![CDATA[<div>'
            + _row(second_id, "ACTA DE SESIÓN", "02/12/2026")
            + '</div>]]></component>'
            '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
            '</ajax-response>'
        )
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requested), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(
            {row["documento_id"] for row in result.anuncios}, {first_id, second_id}
        )


if __name__ == "__main__":
    unittest.main()
