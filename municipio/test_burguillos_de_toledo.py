import unittest
from municipio.adapters.burguillos_de_toledo import parse_bandos_page


class BandosParserTests(unittest.TestCase):
    def test_includes_non_urbanism_notice(self):
        page = '''<article><h2><a href="/2024/01/aviso-cambio-electoral/">Las votaciones del 23J serán en la Casa de la Cultura</a></h2></article>'''
        rows, pages = parse_bandos_page(page, 'https://www.burguillosdetoledo.org/bandos/')
        self.assertEqual(pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Las votaciones del 23J serán en la Casa de la Cultura')

    def test_follows_archive_pagination(self):
        page = '''<a href="/2024/04/limpieza/">Campaña de limpieza de parcelas</a><a class="next page-numbers" href="https://www.burguillosdetoledo.org/bandos/page/2/">Siguiente</a>'''
        rows, pages = parse_bandos_page(page, 'https://www.burguillosdetoledo.org/bandos/')
        self.assertEqual(len(rows), 1)
        self.assertEqual(pages, ['https://www.burguillosdetoledo.org/bandos/page/2/'])


if __name__ == '__main__':
    unittest.main()
