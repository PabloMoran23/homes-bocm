from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://elcastillodelasguardas.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1/2026</td>
    <td class="class_folderName">Selecciones de Personal y Provisiones de Puestos</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Publicación de resultados del proceso selectivo</td>
    <td class="class_dateFrom">04/12/2026</td></tr>'''


class ElCastilloGestionaTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_catalog_metadata(self):
        html = _row("11111111-1111-4111-8111-111111111111", "Resolución selección personal", "Empleo")
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Resolución selección personal")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["procedimiento"], "Selecciones de Personal y Provisiones de Puestos")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_reader_follows_more_publications_and_deduplicates(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = _row(first_id, "Resolución selección personal") + '''
          <div class="more_results" id="pager"><button onclick="wicketAjaxGet('../?x=next')">Más</button></div>'''
        final = '<ajax-response><component id="table"><![CDATA[' + _row(second_id, "Aprobación definitiva presupuesto") + '''</component>
          <component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'''
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else final

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 2)
        self.assertIn("Aprobación definitiva presupuesto", [r["titulo"] for r in result.anuncios])


if __name__ == "__main__":
    unittest.main()
