import unittest
from unittest.mock import patch

from municipio.adapters.touro import BOARD, TouroAyuntamientoAdapter, _page_links, _records


class TouroBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_explicit_date(self):
        html = '''<div class="noticia"><h3><a href="/sxc/gl/informacion/tablon/2026/ANUNCIO_1.html">ALCALDÍA</a></h3><p class="fecha">18/11/2026</p><p>Modificación de créditos.</p></div>'''
        rows = _records(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "ALCALDÍA")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-18")
        self.assertEqual(rows[0]["descripcion"], "Modificación de créditos.")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_follows_all_pagination_pages_and_deduplicates(self):
        class Response:
            def __init__(self, text, url=BOARD): self.text, self.url = text, url
            def raise_for_status(self): pass
        first = '<div class="noticia"><h3><a href="/sxc/gl/informacion/tablon/2026/A.html">Bando</a></h3></div><div id="pagination"><a href="?page=2">2</a></div>'
        second = '<div class="noticia"><h3><a href="/sxc/gl/informacion/tablon/2026/B.html">Subvención</a></h3></div>'
        class Session:
            def get(self, url, **kwargs): return Response('<form></form>')
            def post(self, url, **kwargs): return Response(first, url)
        with patch('municipio.adapters.touro.requests.Session', return_value=Session()):
            with patch('municipio.adapters.touro.date') as mocked_date:
                mocked_date.today.return_value.strftime.return_value = '05/12/2026'
                # The date class is also used only to build the search end date.
                with patch('municipio.adapters.touro._records', side_effect=[_records(first, BOARD), _records(second, BOARD)]):
                    result = TouroAyuntamientoAdapter('touro').read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)

    def test_pagination_links_are_scoped_and_absolute(self):
        html = '<div id="pagination"><a href="?page=2">2</a><a href="https://evil.example/">3</a></div>'
        self.assertEqual(_page_links(html, BOARD), ['https://sede.touro.gal/sxc/gl/informacion/tablon/index.html?page=2'])


if __name__ == '__main__':
    unittest.main()
