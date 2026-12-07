"""Deterministic tests for the configured Lekunberri Gestiona board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.adapters.lekunberri import LekunberriAyuntamientoAdapter


BOARD = "https://lekunberri.egoitzaelektronikoa.eus/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{doc_id}"></a></td>
    <td class="class_folderCode">EXP/1</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_dateFrom">{date}</td></tr>'''


class LekunberriBoardTests(unittest.TestCase):
    def test_siun_current_plan_record(self):
        rows = [{"idInstrumento": 15660, "municipio": "LEKUNBERRI", "tipoInstrumento": "Plan General Municipal",
                 "fechaDefinitiva": "2010-09-29T00:00:00"}]
        plan = LekunberriAyuntamientoAdapter.parse_projects(rows)[0]
        self.assertEqual(plan["siun_id"], 15660)
        self.assertEqual(plan["fecha_aprob"], "2010-09-29")
        self.assertIsNone(plan["lat"])

    def test_non_urbanism_notice_is_preserved(self):
        html = row("11111111-1111-1111-1111-111111111111", "Convocatoria de empleo", "Empleo", "03/02/2025")
        result = read_board(BOARD, fetch=lambda request: html, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2025-02-03")
        self.assertFalse(result.truncated)

    def test_reads_next_ajax_page_and_deduplicates(self):
        first = (row("11111111-1111-1111-1111-111111111111", "Convocatoria", "Empleo", "03/02/2025") +
                 '<a class="more_results" wicketAjaxGet("/board/more"); id="more">Mostrar más</a>')
        second = '<ajax-response>' + row("22222222-2222-2222-2222-222222222222", "Ordenanza", "Normativa", "04/02/2025") + '</ajax-response>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({notice["titulo"] for notice in result.anuncios}, {"Convocatoria", "Ordenanza"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
