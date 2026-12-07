import unittest

from municipio.adapters.aranga import parse_sede_list, parse_wp_archive


class ArangaParserTests(unittest.TestCase):
    def test_sede_captures_non_urbanism_notice_and_explicit_date(self):
        page = '''<div class="noticia top40"><h3><a href="/sxc/gl/informacion/tablon/2026/ANUNCIO_PROG_1.html" title="Alcaldía">Alcaldía</a></h3><p class="fecha">17/11/2026</p><p>BANDO RENOVACION DNI EN BETANZOS</p></div>'''
        rows = parse_sede_list(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO RENOVACION DNI EN BETANZOS")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-17")
        self.assertEqual(rows[0]["categoria"], "Taboleiro de anuncios")
        self.assertEqual(rows[0]["url"], "https://sede.aranga.gal/sxc/gl/informacion/tablon/2026/ANUNCIO_PROG_1.html")

    def test_official_archive_pagination(self):
        page1 = '''<article><div class="post-meta"><span class="post-date"><span class="right ova-meta-general">01/02/2025</span></span></div><h2 class="post-title"><a href="/taboleiro-de-anuncios/aviso/">Aviso de corte de estrada</a></h2><div class="post-excerpt"><p>Corte por obras.</p></div></article><ul><li><a href="/categoria/taboleiro-de-anuncios/page/2/">2</a></li></ul>'''
        rows, next_page = parse_wp_archive(page1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aviso de corte de estrada")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-02-01")
        self.assertEqual(next_page, "https://aranga.gal/categoria/taboleiro-de-anuncios/page/2/")
        page2 = '''<article><h2><a href="/taboleiro-de-anuncios/aviso-2/">Novo aviso</a></h2></article><ul><li><a href="/categoria/taboleiro-de-anuncios/">1</a></li></ul>'''
        second, second_next = parse_wp_archive(page2, next_page)
        self.assertEqual(len(second), 1)
        self.assertEqual(second[0]["titulo"], "Novo aviso")
        self.assertIsNone(second_next)


if __name__ == "__main__":
    unittest.main()
