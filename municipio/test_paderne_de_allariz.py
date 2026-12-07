import unittest
from municipio.adapters.paderne_de_allariz import parse_bandos_page


class PaderneBandosParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = '''<article><h3 class="entry-title"><a href="https://padernedeallariz.net/obradoiro/">Obradoiro de robótica</a></h3><time datetime="2026-11-25T12:03:30+00:00">25 novembro</time><div class="entry-content">Actividade para cativos</div></article>'''
        rows, next_url = parse_bandos_page(html, "https://padernedeallariz.net/category/bandos/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Obradoiro de robótica")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-25")
        self.assertEqual(rows[0]["descripcion"], "Actividade para cativos")
        self.assertIsNone(next_url)

    def test_archive_pagination(self):
        html = '''<article><h2 class="entry-title"><a href="/aviso/">Aviso</a></h2></article><nav class="nav-links"><a class="next page-numbers" href="/category/bandos/page/2/">→</a></nav>'''
        rows, next_url = parse_bandos_page(html, "https://padernedeallariz.net/category/bandos/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(next_url, "https://padernedeallariz.net/category/bandos/page/2/")


if __name__ == "__main__":
    unittest.main()
