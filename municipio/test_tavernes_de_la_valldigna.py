import unittest
from unittest.mock import patch

from municipio.adapters import tavernes_de_la_valldigna as adapter


class TavernesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = '''<table><tr><td>4/12/2026 - 15/1/2027</td><td><a href="anuncio.aspx?id=12">Aprovació del calendari fiscal</a></td></tr></table>'''
        rows, next_page = adapter.parse_board_page(html, adapter.SETTINGS['board'])
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Aprovació del calendari fiscal')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-12-04')
        self.assertEqual(rows[0]['fecha_fin'], '2027-01-15')

    def test_follows_all_public_listing_pages_and_unions_rss(self):
        first = '''<table><tr><td>1/12/2026</td><td><a href="anuncio.aspx?id=1">Bando</a></td></tr></table><a rel="next" href="?page=2">Siguiente</a>'''
        second = '''<table><tr><td>2/12/2026</td><td><a href="anuncio.aspx?id=2">Anuncio empleo</a></td></tr></table>'''
        rss = '''<rss><channel><item><title>Bando</title><link>https://tavernesdevalldigna.sede.dival.es/tablondeanuncios/anuncio.aspx?id=1</link><pubDate>Tue, 01 Dec 2026 00:00:00 GMT</pubDate></item></channel></rss>'''

        class Response:
            def __init__(self, text, url):
                self.text, self.url = text, url
            def raise_for_status(self):
                pass

        class Session:
            headers = {}
            def get(self, url, timeout):
                if 'rss' in url:
                    return Response(rss, url)
                if 'page=2' in url:
                    return Response(second, url)
                return Response(first, url)

        with patch.object(adapter.requests, 'Session', return_value=Session()):
            result = adapter.TavernesDeLaValldignaAdapter().read_anuncios(adapter.SETTINGS['board'])
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row['titulo'] for row in result.anuncios}, {'Bando', 'Anuncio empleo'})


if __name__ == '__main__':
    unittest.main()
