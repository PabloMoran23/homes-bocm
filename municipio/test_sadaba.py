"""Deterministic tests for Sádaba's shared Gestiona board integration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Juzgado de Paz</td>
    <td class="class_boardCategory">Bandos</td><td class="class_description">Aviso público</td>
    <td class="class_dateFrom">06/12/2026</td></tr>'''


class SadabaBoardTests(unittest.TestCase):
    def test_all_categories_and_two_page_capture(self):
        first = '<table>' + _row('11111111-1111-4111-8111-111111111111', 'Bando Juez de Paz') + '</table>'
        first += '<a class="more_results" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        second = '<table>' + _row('22222222-2222-4222-8222-222222222222', 'Aviso ludoteca') + '</table>'
        requests = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(
            'https://sadaba.sedelectronica.es/board/', fetch=fake_fetch,
            delay_s=0, sleep=lambda _: None,
        )
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        notice = result.anuncios[0]
        self.assertEqual(notice['titulo'], 'Bando Juez de Paz')
        self.assertEqual(notice['categoria'], 'Bandos')
        self.assertEqual(notice['procedimiento'], 'Juzgado de Paz')
        self.assertEqual(notice['fecha_publicacion'], '2026-12-06')
        self.assertEqual(notice['url'], 'https://sadaba.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111')


if __name__ == '__main__':
    unittest.main()
