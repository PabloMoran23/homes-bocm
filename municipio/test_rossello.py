import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_description">Public notice description</td></tr>'''


class RosselloBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_across_pages(self):
        first = '<table>' + _row('11111111-1111-1111-1111-111111111111', 'Convocatòria de personal') + '</table>' + \
            '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/board/page2\')">Mostrar més</a>'
        second = '<table>' + _row('22222222-2222-2222-2222-222222222222', 'Aprovació del padró fiscal') + '</table>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board('https://rossello.eadministracio.cat/board/', fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row['titulo'] for row in result.anuncios], ['Convocatòria de personal', 'Aprovació del padró fiscal'])
        self.assertTrue(result.anuncios[0]['id'].startswith('gestiona-'))
