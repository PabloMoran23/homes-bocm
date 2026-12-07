from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, expediente: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">{expediente}</td>
    <td class="class_boardCategory">Anuncios</td>
    <td><a href="/preview-document/{doc_id}">Ver</a></td></tr>'''


class LlucenaGestionaTests(unittest.TestCase):
    def test_notice_from_non_urbanism_category_is_kept(self):
        page = '<table>' + _row('11111111-1111-1111-1111-111111111111', 'Anuncio', '813/2026') + '</table>'
        from municipio.gestiona_board import parse_rows
        rows = parse_rows(page, 'https://lucenadelcid.sedelectronica.es/board/')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['categoria'], 'Anuncios')
        self.assertEqual(rows[0]['expediente'], '813/2026')

    def test_reads_multiple_pages_and_deduplicates(self):
        first = '''<table>''' + _row('11111111-1111-1111-1111-111111111111', 'Bando', '1/2026') + '''</table>
          <div id="pager"><a class="more_results" href="/next" onclick="wicketAjaxGet('/next')">Mostrar más</a></div>'''
        second = '<ajax-response>' + _row('22222222-2222-2222-2222-222222222222', 'Anuncio cultural', '2/2026') + '</ajax-response>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board('https://lucenadelcid.sedelectronica.es/board/', fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row['titulo'] for row in result.anuncios}, {'Bando', 'Anuncio cultural'})


if __name__ == '__main__':
    unittest.main()
