"""Deterministic parser and pagination checks for Campillo's notice source."""
from __future__ import annotations

import html
import unittest
from urllib.request import Request

from municipio.adapters.campillo_de_altobuey import CampilloDeAltobueyAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://campillodealtobuey.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">{doc_id[:8]}</td>
    <td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción de {title}</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class GestionaNoticeReaderTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_metadata(self):
        first = '<table>' + row(
            "b9a4fa23-ea8c-4477-924f-fd6f5a25522a",
            "Aprobación inicial del presupuesto municipal",
            "Presupuesto",
            "04/12/2026",
        ) + '</table>'
        first += '''<a class="more_results" id="pager"
            href="#" onclick="wicketAjaxGet('/next-page')">Mostrar más</a>'''

        result = read_board(
            BOARD,
            delay_s=0,
            fetch=lambda request: first,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Presupuesto")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertIn("presupuesto", result.anuncios[0]["titulo"].lower())

    def test_reads_second_page_and_finishes(self):
        first_row = row(
            "b9a4fa23-ea8c-4477-924f-fd6f5a25522a", "Aviso municipal", "Bandos", "04/12/2026"
        )
        second_row = row(
            "a4f97ffc-f70b-4440-8d65-9ea7ca5401e0", "Aprobación presupuesto", "Presupuesto", "05/12/2026"
        )
        first = f'''<table>{first_row}</table><a class="more_results" id="pager"
            href="#" onclick="wicketAjaxGet('/next-page')">Mostrar más</a>'''
        final_page = (
            '<ajax-response>'
            '<component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;</component>'
            f'<component id="rows">{html.escape(second_row)}</component>'
            '</ajax-response>'
        )
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else final_page

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Presupuesto")


class PlanningArchiveParserTests(unittest.TestCase):
    def test_extracts_planning_record_and_next_archive_page(self):
        page = '''<div class="views-row"><article class="node--type-acuerdo-expediente-urbanistico"
            data-history-node-id="42" about="/urbanismo/acuerdos/test-record">
            <h3 class="article__title">Aprobación definitiva de modificación puntual</h3>
            <div class="field--name-field-expediente-fecha">11/05/2021</div>
            <div class="field--name-field-poblacion">Campillo de Altobuey</div>
            <a class="article__download" href="/sites/default/files/plan.pdf">plan.pdf</a>
            </article></div>
            <ul class="pager"><a href="?title=Campillo+de+Altobuey&amp;page=1">Siguiente &gt;</a></ul>'''
        rows, next_pages = CampilloDeAltobueyAyuntamientoAdapter.parse_planning_page(
            page, "https://urbanismo.castillalamancha.es/acuerdos-expedientes?title=Campillo"
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_acuerdo"], "2021-05-11")
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://urbanismo.castillalamancha.es/sites/default/files/plan.pdf")
        self.assertEqual(len(next_pages), 1)
        self.assertIn("page=1", next_pages[0])


if __name__ == "__main__":
    unittest.main()
