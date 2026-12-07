import unittest
from municipio.adapters.belorado import ARCHIVE, parse_archive_page, read_archive


class BeloradoArchiveTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_date_and_stable_id(self):
        html = '''<article><time datetime="2026-10-02T12:00:00Z">2026-10-02</time>
          <a href="/noticias/reunion-informativa-escuela-municipal-de-musica-de-belorado">Reunión informativa Escuela Municipal de Música</a></article>'''
        rows, pages = parse_archive_page('https://www.aytobelorado.org/anuncios', html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Reunión informativa Escuela Municipal de Música')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-10-02')
        self.assertTrue(rows[0]['url'].startswith('https://'))
        self.assertTrue(rows[0]['id'].startswith('belorado-web-'))
        self.assertEqual(pages, set())

    def test_pager_exposes_multiple_pages(self):
        html = '''<a href="?page=0">1</a><a href="?page=1">2</a><a href="?page=2">3</a>
        <a href="/noticias/suertes-de-lena">Suertes de leña</a>
        <time datetime="2026-09-10T12:00:00Z">2026-09-10</time>'''
        rows, pages = parse_archive_page('https://www.aytobelorado.org/anuncios', html)
        self.assertEqual(pages, {0, 1, 2})
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-09-10')

    def test_archive_reader_visits_every_page(self):
        pages = {
            ARCHIVE: '<a href="?page=0">1</a><a href="?page=1">2</a><a href="/noticias/a">Aviso A</a>',
            ARCHIVE + '?page=1': '<a href="?page=0">1</a><a href="?page=1">2</a><a href="/noticias/b">Aviso B</a>',
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        rows, count = read_archive(fetch)
        self.assertEqual(visited, [ARCHIVE, ARCHIVE + '?page=1'])
        self.assertEqual(count, 2)
        self.assertEqual({row['titulo'] for row in rows}, {'Aviso A', 'Aviso B'})


if __name__ == '__main__':
    unittest.main()
