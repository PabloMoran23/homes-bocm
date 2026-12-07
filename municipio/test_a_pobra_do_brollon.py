"""Deterministic tests for A Pobra do Brollón's official notice capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://concelloapobradobrollon.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Procedemento</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Detalle publicado</td>
    <td class="class_dateFrom">02/12/2026</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class PobraDoBrollonBoardTests(unittest.TestCase):
    def test_reads_all_categories_across_pages(self) -> None:
        first = (
            '<table>' + _row('11111111-1111-4111-8111-111111111111', 'Aviso cultural', 'Anuncios')
            + '</table><div id="pager"><a class="more_results" '
            'href="#" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a></div>'
        )
        final = (
            '<ajax-response><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>]]></component>'
            '<component id="rows"><![CDATA['
            + _row('22222222-2222-4222-8222-222222222222', 'Regra municipal', 'Normativa')
            + ']]></component></ajax-response>'
        )
        calls: list[Request] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request)
            return first if len(calls) == 1 else final

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row['categoria'] for row in result.anuncios], ['Anuncios', 'Normativa'])
        self.assertEqual(result.anuncios[0]['fecha_publicacion'], '2026-12-02')
        self.assertTrue(all(row['url'].startswith('https://concelloapobradobrollon.sedelectronica.es/preview-document/')
                            for row in result.anuncios))


if __name__ == '__main__':
    unittest.main()
