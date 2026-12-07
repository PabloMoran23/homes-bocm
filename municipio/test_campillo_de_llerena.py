import unittest
from municipio.adapters.campillo_de_llerena import parse_bop_page, read_bop_archive


class CampilloNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '''<ul><li>01-09-26 <a href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=77&amp;FechaSolicitada=202609010000" title="[123/2026] Bases de ayudas escolares">[123/2026] Bases de ayudas escolares</a></li></ul>'''
        rows, following = parse_bop_page(page)
        self.assertIsNone(following)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], '[123/2026] Bases de ayudas escolares')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-09-01')
        self.assertTrue(rows[0]['id'].endswith('77'))

    def test_all_exposed_pages_are_followed_and_deduplicated(self):
        first = '''<ul><li>01-09-26 <a href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=1">Aviso general</a></li></ul><a rel="next" href="bop.php?pagina=2">Siguiente</a>'''
        second = '''<ul><li>02-09-26 <a href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=2">Bases de ayudas escolares</a></li></ul>'''
        visited = []
        def fetch(url):
            visited.append(url)
            return first if len(visited) == 1 else second
        rows, truncated, pages = read_bop_archive(fetch, 'https://campillodellerena.es/bop.php')
        self.assertFalse(truncated)
        self.assertEqual((len(rows), pages), (2, 2))
        self.assertEqual(visited[-1], 'https://campillodellerena.es/bop.php?pagina=2')


if __name__ == '__main__':
    unittest.main()
