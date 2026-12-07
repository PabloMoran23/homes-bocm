from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://concellodequiroga.sedelectronica.es/board/"


def _row(doc_id: str, title: str, expediente: str, published: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        f'<td class="class_folderCode">{expediente}</td>'
        '<td class="class_folderName">Selección de persoal</td>'
        '<td class="class_boardCategory">Emprego</td>'
        f'<td class="class_description">{title}</td>'
        f'<td class="class_dateFrom">{published}</td></tr>'
    )


class QuirogaGestionaTests(unittest.TestCase):
    def test_reads_non_urbanism_notice(self) -> None:
        doc_id = "12345678-1234-1234-1234-123456789abc"
        html = "<table>" + _row(doc_id, "Bases contratación brigada incendios", "687/2026", "02/07/2026") + "</table>"
        result = read_board(BOARD, fetch=lambda request: html, sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Bases contratación brigada incendios")
        self.assertEqual(notice["categoria"], "Emprego")
        self.assertEqual(notice["fecha_publicacion"], "2026-07-02")
        self.assertTrue(notice["url"].startswith("https://concellodequiroga.sedelectronica.es/preview-document/"))

    def test_reads_all_pages_and_deduplicates(self) -> None:
        first_id = "11111111-1111-1111-1111-111111111111"
        second_id = "22222222-2222-2222-2222-222222222222"
        third_id = "33333333-3333-3333-3333-333333333333"
        first = (
            "<table>" + _row(first_id, "Bases contratación brigada incendios", "687/2026", "02/07/2026")
            + _row(second_id, "Lista provisional brigada", "687/2026", "03/07/2026")
            + "</table><a class=\"more_results\" onclick=\"wicketAjaxGet('/next')\">Más</a>"
        )
        second = (
            "<ajax-response><component id=\"results\"><![CDATA[<table>"
            + _row(second_id, "Lista provisional brigada", "687/2026", "03/07/2026")
            + _row(third_id, "Lista definitiva brigada", "687/2026", "10/07/2026")
            + "</table>]]></component></ajax-response>"
        )
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
