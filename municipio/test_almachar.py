import unittest
from unittest.mock import patch

from municipio.adapters.almachar import BOARD, AlmacharAyuntamientoAdapter, parse_board_page


def _page(rows, next_url=None):
    links = f'<nav class="pagination"><a href="{next_url}">2</a></nav>' if next_url else ''
    content = ''.join(
        '<tr><td>03/12/2026</td><td>{}</td><td>Secretaría</td><td>Descripción</td>'
        '<td><form><input name="ID" value="{}"></form></td></tr>'.format(title, key)
        for title, key in rows
    )
    return '<table class="grid card-list-table">' + content + '</table>' + links


class AlmacharParserTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_date(self):
        rows, pages, recognized = parse_board_page(
            _page([('Bolsa de empleo de auxiliar administrativo', 'notice-1')]), BOARD
        )
        self.assertTrue(recognized)
        self.assertEqual(pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Bolsa de empleo de auxiliar administrativo')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-12-03')
        self.assertEqual(rows[0]['documento_id'], 'notice-1')

    def test_discovers_pagination_target(self):
        rows, pages, recognized = parse_board_page(
            _page([('Primer aviso', '1')], 'https://sede.malaga.es/almachar/tablon-de-anuncios/?pagina=2'), BOARD
        )
        self.assertTrue(recognized)
        self.assertEqual(len(rows), 1)
        self.assertEqual(pages, ['https://sede.malaga.es/almachar/tablon-de-anuncios/?pagina=2'])

    def test_reads_all_pages_and_deduplicates(self):
        page2 = 'https://sede.malaga.es/almachar/tablon-de-anuncios/?pagina=2'
        class Response:
            def __init__(self, text, url): self.text, self.url = text, url
            def raise_for_status(self): pass
        class Session:
            headers = {}
            def get(self, url, timeout):
                if url == BOARD:
                    return Response(_page([('Primero', 'one')], page2), url)
                return Response(_page([('Segundo', 'two')]), url)
            def post(self, url, data, timeout):
                raise AssertionError('fixture has no detail tokens')
        with patch('municipio.adapters.almachar.requests.Session', return_value=Session()):
            result = AlmacharAyuntamientoAdapter('almachar').read_anuncios(BOARD)
        self.assertEqual([row['documento_id'] for row in result.anuncios], ['one', 'two'])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_unrecognized_page_is_not_complete_empty_board(self):
        rows, pages, recognized = parse_board_page('<html>maintenance</html>', BOARD)
        self.assertFalse(recognized)
        self.assertEqual((rows, pages), ([], []))


if __name__ == '__main__':
    unittest.main()
