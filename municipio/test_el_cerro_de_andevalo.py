import unittest
from municipio.adapters.el_cerro_de_andevalo import ARCHIVE_ROOT, ARCHIVE_URL, parse_archive_page


class ArchiveParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = f'''<h3>Tablón</h3><a href="{ARCHIVE_ROOT}tablon/convocatoria-empleo.pdf">Convocatoria bolsa de empleo</a>'''
        rows, _ = parse_archive_page(page, 'https://www.elcerrodeandevalo.es/archive/')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Convocatoria bolsa de empleo')
        self.assertEqual(rows[0]['categoria'], 'tablon')
        self.assertEqual(rows[0]['url'], 'https://www.elcerrodeandevalo.es' + ARCHIVE_ROOT + 'tablon/convocatoria-empleo.pdf')

    def test_pagination_url_is_discovered(self):
        page = f'''<a href="{ARCHIVE_ROOT}edictos/ordenanza.pdf">Ordenanza</a>
                   <a href="?pagegalleryfiles--=2#galleryfiles--">2</a>'''
        rows, pages = parse_archive_page(page, ARCHIVE_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(pages, [ARCHIVE_URL + '?pagegalleryfiles--=2'])

    def test_rejects_non_municipal_and_external_files(self):
        page = '''<a href="https://example.org/a.pdf">outside</a>
                  <a href="/export/other/a.pdf">other</a>'''
        rows, _ = parse_archive_page(page, 'https://www.elcerrodeandevalo.es/')
        self.assertEqual(rows, [])


if __name__ == '__main__':
    unittest.main()
