"""Deterministic tests for Ribesalbes' shared Gestiona announcement capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://ribesalbes.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str, category: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-2026-{doc_id[:4]}</td>
    <td class="class_folderName">Secretaría</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción de prueba</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/board/preview-document/{doc_id}">Documento</a></td></tr>'''


class RibesalbesGestionaReaderTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_paginates_all_rows(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = f'''<table>{row(first_id, "Aprobación inicial del Presupuesto", "03/12/2026", "Hacienda")}</table>
        <a class="more_results" href="#" onclick="wicketAjaxGet('/board/?wicket:interface=next')">Mostrar más</a>'''
        second = f'''<ajax-response><component id="rows"><![CDATA[<table>{row(second_id, "Bando de información pública", "04/12/2026", "General")}</table>]]></component></ajax-response>'''
        responses = [first, second]
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return responses.pop(0)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {item["titulo"]: item for item in result.anuncios}
        budget_notice = by_title["Aprobación inicial del Presupuesto"]
        self.assertEqual(budget_notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(budget_notice["categoria"], "Hacienda")
        self.assertEqual(by_title["Bando de información pública"]["fecha_publicacion"], "2026-12-04")


if __name__ == "__main__":
    unittest.main()
