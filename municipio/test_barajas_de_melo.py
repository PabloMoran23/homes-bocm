"""Deterministic tests for the Barajas de Melo Gestiona adapter."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.barajas_de_melo import BarajasDeMeloAdapter
from municipio.gestiona_board import read_board


BOARD = "https://barajasdemelo.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, procedure: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td><td class="class_dateFrom">01/02/2025</td>
    <td class="class_description">Public notice</td>
    <td><a href="/preview-document/{doc_id}">document</a></td></tr>'''


class BarajasDeMeloTests(unittest.TestCase):
    def test_adapter_uses_shared_gestiona_reader(self):
        adapter = BarajasDeMeloAdapter("barajas-de-melo")
        self.assertEqual(adapter.read_anuncios.__func__, BarajasDeMeloAdapter.read_anuncios)
        self.assertEqual(adapter.base_url, "https://barajasdemelo.sedelectronica.es")

    def test_non_urbanism_notice_is_kept(self):
        html = '<table>' + row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo", "Selección") + '</table>'
        captured = {}

        def fetch(request: Request) -> str:
            captured["url"] = request.full_url
            return html

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["procedimiento"], "Selección")
        self.assertEqual(notice["fecha_publicacion"], "2025-02-01")
        self.assertEqual(captured["url"], BOARD)

    def test_reads_all_exposed_pages_and_deduplicates(self):
        first = (row("00000000-0000-0000-0000-000000000001", "Convocatoria", "Empleo", "Selección")
                 + '<a class="more_results" id="pager" href="#" onclick="wicketAjaxGet(\'/next-page\')">Más</a>')
        second = ('<ajax-response>' + row("00000000-0000-0000-0000-000000000002", "Aprobación de presupuesto", "Régimen económico", "Presupuesto")
                  + row("00000000-0000-0000-0000-000000000001", "Convocatoria", "Empleo", "Selección")
                  + '</ajax-response>')
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({notice["titulo"] for notice in result.anuncios},
                         {"Convocatoria", "Aprobación de presupuesto"})

    def test_planning_parser_preserves_official_date_and_attachment(self):
        page = '''<div class="news__result">Mostrando 1 - 1 de 1 expediente/s encontrados</div>
        <div class="views-row"><article class="node--type-acuerdo-expediente-urbanistico"
        about="/urbanismo/acuerdos/test-record" data-history-node-id="8123">
        <h3 class="article__title">Calificación de nave en Barajas de Melo</h3>
        <div class="field--name-field-expediente-fecha">18/06/2021</div>
        <div class="field--name-field-poblacion">Barajas de Melo</div>
        <div class="field--name-field-expediente-fichero"><a href="/sites/default/files/expedientes/test.pdf">test.pdf</a></div>
        </article></div>'''
        rows, total = BarajasDeMeloAdapter.parse_planning_page(page)
        self.assertEqual(total, 1)
        self.assertEqual(rows[0]["id"], "jccm-urbanismo-8123")
        self.assertEqual(rows[0]["fecha_acuerdo"], "2021-06-18")
        self.assertEqual(rows[0]["documentos"][0]["url"],
                         "https://urbanismo.castillalamancha.es/sites/default/files/expedientes/test.pdf")

    def test_planning_reader_follows_multiple_pages(self):
        def item(number: int) -> str:
            return f'''<div class="views-row"><article class="node--type-acuerdo-expediente-urbanistico"
            about="/urbanismo/acuerdos/record-{number}" data-history-node-id="{number}">
            <h3 class="article__title">Calificación {number} Barajas de Melo</h3>
            <div class="field--name-field-expediente-fecha">03/09/2021</div>
            <div class="field--name-field-poblacion">Barajas de Melo</div></article></div>'''

        pages = {
            0: '<div class="news__result">Mostrando 1 - 12 de 13 expediente/s encontrados</div>' + ''.join(item(n) for n in range(1, 13)),
            1: '<div class="news__result">Mostrando 13 - 13 de 13 expediente/s encontrados</div>' + item(13),
        }
        visited = []

        def fetch(url: str) -> str:
            visited.append(url)
            page_number = 1 if "page=1" in url else 0
            return pages[page_number]

        adapter = BarajasDeMeloAdapter("barajas-de-melo")
        rows, total, truncated = adapter.read_planning(fetch=fetch, delay_s=0)
        self.assertEqual(len(visited), 2)
        self.assertEqual(total, 13)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 13)
        self.assertIn("page=1", visited[1])


if __name__ == "__main__":
    unittest.main()
