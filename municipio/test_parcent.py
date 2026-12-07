import unittest
from unittest.mock import patch

from municipio.adapters.parcent import ParcentAyuntamientoAdapter, parse_archive


PAGE_1 = '''<article class="elementor-post post-123 category-empleo-publico">
<h3 class="elementor-post__title"><a href="https://www.parcent.es/convocatoria-empleo/">Convocatoria de empleo público</a></h3>
<span class="elementor-post-date">noviembre 23, 2026</span><div class="elementor-post__excerpt"><p>Una convocatoria municipal.</p></div></article>
<div class="elementor-pagination"><a>Siguiente »</a></div>'''
PAGE_2 = '''<article class="elementor-post post-456 category-subvenciones">
<h3 class="elementor-post__title"><a href="https://www.parcent.es/ayuda-cultural/">Ayuda para actividad cultural</a></h3>
<span class="elementor-post-date">15 de octubre de 2026</span></article>'''


class Response:
    def __init__(self, text, url):
        self.text, self.url = text, url

    def raise_for_status(self):
        return None


class Session:
    def __init__(self):
        self.headers = {}
        self.visited = []

    def get(self, url, timeout):
        self.visited.append(url)
        if url.endswith('/category/edicto/'):
            return Response(PAGE_1.replace('<a>Siguiente »</a>', '<a href="https://www.parcent.es/category/edicto/page/2/">Siguiente »</a>'), url)
        if url.endswith('/category/edicto/page/2/'):
            return Response(PAGE_2, url)
        if url.endswith('/convocatoria-empleo/') or url.endswith('/ayuda-cultural/'):
            return Response('<article><h1>Notice</h1><div class="entry-content"></div></article>', url)
        raise AssertionError(url)


class ParcentAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        rows, next_url = parse_archive(PAGE_1, 'https://www.parcent.es/category/edicto/')
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertIn('empleo', rows[0]['titulo'].lower())
        self.assertEqual(rows[0]['categoria'], 'empleo-publico')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-11-23')

    def test_reader_visits_all_advertised_pages_and_keeps_union(self):
        session = Session()
        adapter = ParcentAyuntamientoAdapter()
        with patch('municipio.adapters.parcent.requests.Session', return_value=session):
            result = adapter.read_anuncios('https://www.parcent.es/category/edicto/')
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn('https://www.parcent.es/category/edicto/page/2/', session.visited)
        self.assertEqual(result.anuncios[1]['fecha_publicacion'], '2026-10-15')


if __name__ == '__main__':
    unittest.main()
