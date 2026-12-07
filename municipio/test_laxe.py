import unittest

from municipio.adapters.laxe import parse_list_page


class LaxeBoardParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '''<div class="noticia top40"><h3><a href="/sxc/es/informacion/tablon/2026/ANUNCIO_PROG_X.html">RECURSOS HUMANOS</a></h3><p class="fecha">14/09/2026</p><p>CONTRATACIÓN LABORAL TEMPORAL DE PERSONAL ADMINISTRATIVO</p></div>'''
        rows, _ = parse_list_page(page, "https://sede.laxe.es/sxc/es/informacion/tablon/index.html")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "CONTRATACIÓN LABORAL TEMPORAL DE PERSONAL ADMINISTRATIVO")
        self.assertEqual(rows[0]["categoria"], "RECURSOS HUMANOS")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-09-14")

    def test_pagination_links_are_returned(self):
        page = '''<div class="noticia"><h3><a href="/sxc/es/informacion/tablon/2026/ANUNCIO_PROG_X.html">Alcaldía</a></h3><p>01/02/2026</p><p>Bando</p></div><a href="/sxc/es/informacion/tablon/index.html?page=2">2</a>'''
        rows, pages = parse_list_page(page, "https://sede.laxe.es/sxc/es/informacion/tablon/index.html")
        self.assertEqual(len(rows), 1)
        self.assertEqual(pages, ["https://sede.laxe.es/sxc/es/informacion/tablon/index.html?page=2"])


if __name__ == "__main__":
    unittest.main()
