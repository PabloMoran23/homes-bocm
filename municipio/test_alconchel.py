"""Deterministic tests for Alconchel's shared Gestiona capture configuration."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.alconchel import parse_inventory


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class AlconchelGestionaTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice(self):
        board = "https://alconchel.sedelectronica.es/board/"
        page = (
            '<table><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Bando de corte de agua", "Bandos", "06/12/2026")
            + '</tbody></table>'
        )
        result = read_board(board, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Bandos")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-06")
        self.assertFalse(result.truncated)

    def test_reads_second_page_and_non_urbanism_notice(self):
        board = "https://alconchel.sedelectronica.es/board/"
        first = (
            '<table><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo Público", "05/12/2026")
            + '</tbody></table>'
            '<a id="pager" class="more_results" href="/next" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row("22222222-2222-4222-8222-222222222222", "Bando de fiestas", "Bandos", "04/12/2026")
            + ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Convocatoria de empleo", "Bando de fiestas"])

    def test_planning_inventory_keeps_all_source_statuses(self):
        html = """
        <ul>
          <li><a title="Plan General Municipal" onclick="addTab('/SITEX/ptofiguras/viewsigcat/37381','PGM')">PGM - TR</a></li>
          <li><a title="Normas Subsidiarias (fecha publicación A.D. : 11/03/1995)" onclick="addTab('/SITEX/ptofiguras/viewsigcat/34436','NNSS')">NNSS - V</a></li>
          <li><a title="Modificación antigua" onclick="addTab('/SITEX/ptofiguras/viewsigcat/38824','M-001')">M-001 - NV</a></li>
        </ul>
        """
        rows = parse_inventory(html)
        self.assertEqual(len(rows), 3)
        self.assertEqual([row["estado"] for row in rows], ["En tramitación", "Vigente", "No vigente"])
        self.assertEqual(rows[1]["fecha_publicacion_definitiva"], "1995-03-11")
        self.assertEqual(rows[0]["url"], "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37381")


if __name__ == "__main__":
    unittest.main()
