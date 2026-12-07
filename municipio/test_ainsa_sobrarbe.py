from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://ainsa-sobrarbe.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">{title}</td>
<td class="class_dateFrom">{date}</td></tr>'''


class AinsaSobrarbeBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self):
        page = '<table id="id10">' + row(
            "11111111-1111-4111-8111-111111111111", "Bando de fiestas", "03/12/2026"
        ) + "</table>"
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Bando de fiestas")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")

    def test_follows_ajax_pagination_and_deduplicates(self):
        more = "<div class=\"more_results\" id=\"pager\"><a onclick=\"wicketAjaxGet('../?next')\">Más</a></div>"
        first = '<table id="id10">' + row(
            "11111111-1111-4111-8111-111111111111", "Bando", "03/12/2026"
        ) + "</table>" + more
        second = '<ajax-response>' + row(
            "22222222-2222-4222-8222-222222222222", "Presupuesto", "02/12/2026"
        ) + "</ajax-response>"
        calls = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({notice["titulo"] for notice in result.anuncios}, {"Bando", "Presupuesto"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
