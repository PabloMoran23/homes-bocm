"""Deterministic tests for the San Leonardo de Yagüe announcement setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://sanleonardo.sedelectronica.es/board/"


def _row(document_id: str, title: str, procedure: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
<td class="class_folderCode">12/2026</td><td class="class_folderName">{procedure}</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Notice {title}</td>
<td class="class_dateFrom">{date}</td></tr>'''


class GestionaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_procedure_and_category(self) -> None:
        html = _row("11111111-1111-4111-8111-111111111111", "Electoral roll notice", "Elecciones", "Anuncios", "11/11/2026")
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["procedimiento"], "Elecciones")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-11")
        self.assertTrue(rows[0]["url"].startswith("https://sanleonardo.sedelectronica.es/preview-document/"))

    def test_reads_all_pages_and_deduplicates_rows(self) -> None:
        first = '''<table><tbody>''' + _row(
            "11111111-1111-4111-8111-111111111111", "Electoral roll notice", "Elecciones", "Anuncios", "11/11/2026"
        ) + '''</tbody></table><a id="pager" class="more_results" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second_row = _row(
            "22222222-2222-4222-8222-222222222222", "Initial budget approval", "Presupuesto", "Anuncios", "04/12/2026"
        )
        response = ('<ajax-response><component id="rows"><![CDATA[' + second_row +
                    ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]>'
                    '</component></ajax-response>')
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else response

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Electoral roll notice", "Initial budget approval"])


if __name__ == "__main__":
    unittest.main()
