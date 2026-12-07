"""Deterministic tests for Sierra de Fuentes' shared Gestiona notice capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board

BOARD = "https://sierradefuentes.sedelectronica.es/board/"
DOC1 = "11111111-1111-4111-8111-111111111111"
DOC2 = "22222222-2222-4222-8222-222222222222"


def row(doc: str, title: str, date: str = "01/12/2026") -> str:
    return (f'<tr><td class="class_name">{title}<a href="/preview-document/{doc}"></a></td>'
            f'<td class="class_folderCode">EXP/1</td><td class="class_folderName">Secretaría</td>'
            f'<td class="class_boardCategory">Anuncios</td><td class="class_dateFrom">{date}</td></tr>')


class SierraDeFuentesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        notices = parse_rows(row(DOC1, "Convocatoria de empleo público"), BOARD)
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notices[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(notices[0]["categoria"], "Anuncios")
        self.assertTrue(notices[0]["id"].startswith("gestiona-"))

    def test_reads_all_ajax_pages(self):
        first = ("<table>" + row(DOC1, "Bando de alcaldía") + "</table>"
                 "<a class=\"more_results\" id=\"pager\" onclick=\"wicketAjaxGet('/ajax?page=2')\">Mostrar más</a>")
        final_rows = "<table>" + row(DOC2, "Subvención municipal") + "</table>"
        ajax = ('<ajax-response><component id="table"><![CDATA[' + final_rows +
                ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>')
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else ajax

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Bando de alcaldía", "Subvención municipal"])


if __name__ == "__main__":
    unittest.main()
