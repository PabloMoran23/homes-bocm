import unittest
from unittest.mock import patch

from municipio.adapters.milagro import MilagroAyuntamientoAdapter, parse_archive_page


def archive_page(entries, next_url=None):
    next_link = f'<nav class="pagination"><a class="next page-numbers" href="{next_url}">Siguiente</a></nav>' if next_url else ''
    return '<html><body>' + ''.join(
        '<article class="post category-tablon-de-anuncios-del-ayuntamiento post-' + str(pid) + '">'
        '<h2><a href="https://milagro.es/' + slug + '/">' + title + '</a></h2>'
        '<time datetime="2026-07-03T10:00:00+02:00">3 julio 2026</time>'
        '<div class="entry-summary">' + summary + '</div></article>'
        for pid, slug, title, summary in entries
    ) + next_link + '</body></html>'


class MilagroParserTests(unittest.TestCase):
    def test_archive_captures_non_urbanism_notice_and_absolute_links(self):
        html = archive_page([
            (14132, 'convocatoria-peon', 'Anuncio convocatoria oposición Peón Brigada de Obras y Bases', 'Convocatoria de empleo público')
        ])
        records, next_url = parse_archive_page(html, 'https://milagro.es/category/avisos-del-ayuntamiento/tablon-de-anuncios-del-ayuntamiento/')
        self.assertIsNone(next_url)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['categoria'], 'TABLÓN DE ANUNCIOS DEL AYUNTAMIENTO')
        self.assertEqual(records[0]['fecha_publicacion'], '2026-07-03')
        self.assertEqual(records[0]['url'], 'https://milagro.es/convocatoria-peon/')
        self.assertIn('Peón', records[0]['titulo'])

    def test_archive_pagination_is_followed_and_union_deduplicates(self):
        first_url = 'https://milagro.es/category/avisos-del-ayuntamiento/tablon-de-anuncios-del-ayuntamiento/'
        second_url = first_url + 'page/2/'
        first = archive_page([(1, 'aviso-a', 'Aviso A', 'A')], second_url)
        second = archive_page([(2, 'aviso-b', 'Aviso B', 'B')])
        pages = {first_url: first, second_url: second}
        def fake_get(url, session=None):
            return pages.get(url, '<html><main><article class="entry-content">Notice text</article></main></html>')
        with patch.object(MilagroAyuntamientoAdapter, '_get', side_effect=fake_get):
            # Patch the shared Gestiona call as an empty but valid board result.
            from municipio.gestiona_board import BoardResult
            with patch('municipio.adapters.milagro.read_board', return_value=BoardResult('https://milagro.sedelectronica.es/board/', [], 0, False)):
                adapter = MilagroAyuntamientoAdapter('milagro')
                result = adapter.read_anuncios('https://milagro.sedelectronica.es/board/')
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual({r['titulo'] for r in result.anuncios}, {'Aviso A', 'Aviso B'})


if __name__ == '__main__':
    unittest.main()
