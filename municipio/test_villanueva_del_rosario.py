"""Regression coverage for the official all-category municipal board reader."""
from urllib.request import Request
import unittest

from municipio.gestiona_board import read_board

BOARD = 'https://villanuevadelrosario.sedelectronica.es/board/'


def _row(doc_id: str, title: str, procedure: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_description">Descripción</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class BoardPaginationTest(unittest.TestCase):
    def test_all_categories_and_multiple_pages_are_read(self):
        first = '<table class="board">' + _row(
            '11111111-1111-1111-1111-111111111111', 'Edicto de selección de personal', 'Empleo'
        ) + '</table><a class="more_results" onclick="wicketAjaxGet(\'/next-1\')">Más</a>'
        second = '<table>' + _row(
            '22222222-2222-2222-2222-222222222222', 'Aprobación de ordenanza fiscal', 'Normativa'
        ) + '</table>'
        visited = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row['titulo'] for row in result.anuncios], [
            'Edicto de selección de personal', 'Aprobación de ordenanza fiscal'
        ])
        self.assertEqual(result.anuncios[0]['fuente'], 'gestiona')
        self.assertTrue(result.anuncios[1]['url'].endswith('22222222-2222-2222-2222-222222222222'))


if __name__ == '__main__':
    unittest.main()
