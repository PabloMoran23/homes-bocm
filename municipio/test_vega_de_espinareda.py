"""Deterministic tests for the Vega de Espinareda Gestiona capture setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://vegadeespinareda.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Avisos</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Publicación municipal</td>
<td class="class_dateFrom">{date}</td><td class="class_dateTo">03/01/2027</td>
<td><a href="/preview-document/{doc_id}">Ver</a></td></tr>'''


class VegaGestionaBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        employment = _row("11111111-1111-4111-8111-111111111111", "Bolsa de empleo", "Empleo Público", "01/12/2026")
        general = _row("22222222-2222-4222-8222-222222222222", "Aviso municipal", "Anuncios", "02/12/2026")
        first = f'''<table>{employment}</table>
<a class="more_results" id="pager" href="#" onclick="wicketAjaxGet('/next');return false">Más</a>'''
        second = (
            "<ajax-response><component id=\"rows\"><![CDATA[<table>" + general +
            "</table>]]></component><component id=\"pager\"><![CDATA["
            "<div id=\"pager\" style=\"display:none\"></div>]]></component></ajax-response>"
        )
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if request.full_url == BOARD else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        titles = {row["titulo"] for row in result.anuncios}
        self.assertEqual(titles, {"Bolsa de empleo", "Aviso municipal"})
        notice = next(row for row in result.anuncios if row["titulo"] == "Aviso municipal")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(notice["url"], "https://vegadeespinareda.sedelectronica.es/preview-document/22222222-2222-4222-8222-222222222222")


if __name__ == "__main__":
    unittest.main()
