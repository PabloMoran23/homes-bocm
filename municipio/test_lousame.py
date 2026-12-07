import unittest

from municipio.adapters.lousame import parse_listing


class LousameParserTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_absolute_link(self):
        html = '''<div class="noticia"><h3><a href="/sxc/es/informacion/tablon/2026/ANUNCIO_PROG_1.html">Intervención</a></h3>
        <p class="fecha">07/02/2026</p><p>Calendario fiscal 2026</p></div>'''
        records, _ = parse_listing(html, "https://sede.lousame.es/sxc/es/informacion/tablon/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Calendario fiscal 2026")
        self.assertEqual(records[0]["categoria"], "Intervención")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-02-07")
        self.assertEqual(records[0]["url"], "https://sede.lousame.es/sxc/es/informacion/tablon/2026/ANUNCIO_PROG_1.html")

    def test_discovers_next_page_and_deduplicates_by_stable_id(self):
        one = '''<div class="noticia"><h3><a href="/a/one.html">SECRETARÍA</a></h3><p class="fecha">01/01/2026</p><p>Notice one</p></div>
        <a href="index.html?page=2">2</a>'''
        two = '''<div class="noticia"><h3><a href="/a/two.html">Emprego</a></h3><p class="fecha">02/01/2026</p><p>Notice two</p></div>
        <a href="index.html?page=1">1</a>'''
        first, links = parse_listing(one, "https://sede.lousame.es/sxc/es/informacion/tablon/index.html")
        second, _ = parse_listing(two, "https://sede.lousame.es/sxc/es/informacion/tablon/index.html?page=2")
        merged = {row["id"]: row for row in first + second + first}
        self.assertTrue(any("page=2" in link for link in links))
        self.assertEqual(len(merged), 2)
        self.assertNotEqual(first[0]["id"], second[0]["id"])


if __name__ == "__main__":
    unittest.main()
