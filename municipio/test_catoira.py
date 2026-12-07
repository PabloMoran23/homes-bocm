import unittest
from unittest.mock import patch
from urllib.request import Request

from municipio.adapters import catoira
from municipio.gestiona_board import BoardResult, read_board


def row(doc_id, title, category):
    return f'''<tr><td class="class_name"><a href="https://catoira.sedelectronica.gal/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedemento</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Detalle</td>
    <td class="class_dateFrom">05/12/2026</td></tr>'''


class CatoiraBoardTests(unittest.TestCase):
    def test_pagination_captures_rows_across_pages(self):
        first = '<table><tbody>' + row('11111111-1111-4111-8111-111111111111', 'Aviso laboral', 'Emprego Público') + '</tbody></table>' + '''
        <div class="more_results" id="pager"><button onclick="wicketAjaxGet('/next')">Máis</button></div>'''
        second = row('22222222-2222-4222-8222-222222222222', 'Aviso laboral 2', 'Emprego Público') + '''
        <ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'''

        def fetch(request: Request):
            return first if request.full_url.endswith('/board') else second

        result = read_board('https://catoira.sedelectronica.gal/board', fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_non_urbanism_notice_is_preserved_and_lists_are_union(self):
        employment = {
            'id': 'gestiona-employment-1', 'categoria': 'Emprego Público',
            'titulo': 'Convocatoria de emprego', 'url': 'https://catoira.sedelectronica.gal/preview-document/x',
        }
        duplicate = dict(employment)
        other = {'id': 'gestiona-bando-2', 'categoria': 'Bandos', 'titulo': 'Aviso veciñal', 'url': 'https://catoira.sedelectronica.gal/preview-document/y'}
        u = 'https://catoira.sedelectronica.gal/board'
        results = [BoardResult(u, [employment], 1, False), BoardResult(u, [duplicate, other], 0, False)]
        with patch.object(catoira, 'BOARD_LISTS', ('https://catoira.sedelectronica.gal/board', 'https://catoira.sedelectronica.gal/board/category')):
            with patch.object(catoira, 'read_board', side_effect=results):
                adapter = catoira.CatoiraAyuntamientoAdapter('catoira')
                got = adapter.read_anuncios('https://catoira.sedelectronica.gal/board')
        self.assertEqual({r['id'] for r in got.anuncios}, {'gestiona-employment-1', 'gestiona-bando-2'})
        self.assertIn('Emprego Público', {r['categoria'] for r in got.anuncios})
        self.assertEqual(got.clicks, 1)
        self.assertFalse(got.truncated)


if __name__ == '__main__':
    unittest.main()
