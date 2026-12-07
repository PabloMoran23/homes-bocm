import unittest
from urllib.parse import urlparse

from municipio.gestiona_board import read_board, parse_rows

BOARD = 'https://yunquera.sedelectronica.es/board/'


def row(title, doc_id, category='General'):
    return f'''<tr><td class="class_name">{title}</td><td><a href="/preview-document/{doc_id}">PDF</a></td><td class="class_folderCode">EXP-1</td><td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td><td class="class_dateFrom">02/12/2026</td></tr>'''


def page(rows, more=None):
    link = f'<div id="pager"><a class="more_results" href="javascript:wicketAjaxGet(\'{more}\')">Mostrar más</a></div>' if more else ''
    return '<table>' + ''.join(rows) + '</table>' + link


class YunqueraBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_source_metadata(self):
        doc = '11111111-1111-4111-8111-111111111111'
        records = parse_rows(page([row('Aprobación del padrón fiscal', doc, 'Hacienda')]), BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['titulo'], 'Aprobación del padrón fiscal')
        self.assertEqual(records[0]['categoria'], 'Hacienda')
        self.assertEqual(records[0]['fecha_publicacion'], '2026-12-02')
        self.assertTrue(records[0]['url'].startswith('https://yunquera.sedelectronica.es/'))

    def test_reads_all_pages_and_deduplicates(self):
        first_id = '11111111-1111-4111-8111-111111111111'
        second_id = '22222222-2222-4222-8222-222222222222'
        responses = [
            page([row('Aviso no urbanístico', first_id)], '/board/?ajax=1'),
            page([row('Aviso no urbanístico', first_id), row('Reglamento', second_id)]),
        ]
        requested = []
        def fetch(request):
            requested.append(request.full_url)
            return responses.pop(0)
        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({a['titulo'] for a in result.anuncios}, {'Aviso no urbanístico', 'Reglamento'})


if __name__ == '__main__':
    unittest.main()
