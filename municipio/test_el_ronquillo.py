import unittest
from unittest.mock import patch

from municipio.adapters.el_ronquillo import BOARD, ElRonquilloAyuntamientoAdapter, parse_board_page


def board_page(rows, next_url=None):
    body = ''.join(
        '<tr><td class="hidden">41083</td><td class="hidden">{ref}</td>'
        '<td class="hidden">{category}</td><td class="hidden">/tablon-1.0/servlet/obtenerAnuncio?idAnuncio={doc}</td>'
        '<td class="hidden"></td><td>{title}</td><td>AYUNTAMIENTO DE EL RONQUILLO</td>'
        '<td>{date}</td><td class="hidden">C</td><td class="hidden"></td><td>{expiry}</td><td></td></tr>'.format(**r)
        for r in rows
    )
    link = f'<a href="{next_url}">Siguiente</a>' if next_url else ''
    return f'<html><h1>TABLÓN ELECTRÓNICO DE EDICTOS</h1><table id="row"><tbody>{body}</tbody></table>{link}</html>'


class FakeResponse:
    def __init__(self, text, url):
        self.content = text.encode('iso-8859-1')
        self.encoding = 'ISO-8859-1'
        self.url = url

    def raise_for_status(self):
        pass


class FakeSession:
    def __init__(self, pages):
        self.pages = pages
        self.headers = {}
        self.visited = []

    def get(self, url, timeout):
        self.visited.append(url)
        return FakeResponse(self.pages[url], url)


class ElRonquilloAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_category_and_document_link(self):
        html = board_page([{
            'ref': '42', 'category': 'Empleo', 'doc': 'abc',
            'title': 'Lista provisional de candidatos', 'date': '03/04/2025 09:15:00', 'expiry': '18/04/2025',
        }])
        rows = parse_board_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['categoria'], 'Empleo')
        self.assertEqual(rows[0]['fecha_publicacion'], '2025-04-03')
        self.assertEqual(rows[0]['fecha_fin'], '2025-04-18')
        self.assertTrue(rows[0]['url'].startswith('https://sede.elronquillo.es/tablon-1.0/servlet/obtenerAnuncio'))

    def test_reads_all_pages_and_deduplicates(self):
        second = BOARD + '&page=2'
        session = FakeSession({
            BOARD: board_page([{'ref': '1', 'category': 'Bandos', 'doc': '1', 'title': 'Aviso', 'date': '01/01/2025', 'expiry': ''}], second),
            second: board_page([{'ref': '2', 'category': 'Contratación', 'doc': '2', 'title': 'Licitación', 'date': '02/01/2025', 'expiry': ''}]),
        })
        with patch('municipio.adapters.el_ronquillo.requests.Session', return_value=session):
            result = ElRonquilloAyuntamientoAdapter('el-ronquillo').read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(session.visited), 2)

    def test_invalid_date_is_not_invented(self):
        row = parse_board_page(board_page([{
            'ref': '3', 'category': 'Bandos', 'doc': '3', 'title': 'Bando', 'date': '31/02/2025', 'expiry': '',
        }]))[0]
        self.assertIsNone(row['fecha_publicacion'])
        self.assertIsNone(row['fecha_fin'])


if __name__ == '__main__':
    unittest.main()
