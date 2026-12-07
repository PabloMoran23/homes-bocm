from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{doc_id}">ver</a></td>
<td class="class_boardCategory">{category}</td><td class="class_folderCode">A/1</td></tr>'''


class TamariteBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        first = '<table class="board">' + _row(
            '11111111-1111-4111-8111-111111111111', 'Convocatoria de empleo', 'Empleo Público'
        ) + '</table><a class="more_results" onclick="wicketAjaxGet(\'/next?page=1\')">Más</a>'
        second = '<table class="board">' + _row(
            '22222222-2222-4222-8222-222222222222', 'Bando de fiestas', 'Anuncios'
        ) + '</table>'
        pages = iter((first, second))
        result = read_board(
            'https://tamaritedelitera.sedelectronica.es/board/',
            fetch=lambda request: next(pages),
            sleep=lambda _: None,
        )

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row['categoria'] for row in result.anuncios}, {'Empleo Público', 'Anuncios'})
        self.assertTrue(any(row['titulo'].startswith('Bando de fiestas') for row in result.anuncios))
