import unittest

from municipio.adapters.la_codosera import parse_listing


class LaCodoseraParserTests(unittest.TestCase):
    def test_listing_keeps_non_urban_notice_and_date(self):
        html = '''<ul>
          <li><a class="abrirModal" href="ver.php?pag=123" title="Oferta empleo. 05-12-2025">
          <span>05-12-2025</span><p></p><span>Listado provisional de empleo</span></a></li>
        </ul><nav aria-label="paginacion"><a href="/tablon.php?ini=0">1</a></nav>'''
        rows, pages = parse_listing(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "la-codosera-tabon-123")
        self.assertEqual(rows[0]["titulo"], "Listado provisional de empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-12-05")
        self.assertEqual(pages, ["https://lacodosera.es/tablon.php?ini=0"])

    def test_pagination_urls_are_discovered(self):
        html = '''<a class="abrirModal" href="ver.php?pag=1" title="Asunto. 01-02-2024">01-02-2024 Asunto</a>
        <nav aria-label="paginacion"><a href="/tablon.php?ini=0">1</a>
        <a href="/tablon.php?ini=10">2</a><a href="/tablon.php?ini=148&amp;pag=15">Última</a></nav>'''
        rows, pages = parse_listing(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(pages, ["https://lacodosera.es/tablon.php?ini=0",
                                 "https://lacodosera.es/tablon.php?ini=10",
                                 "https://lacodosera.es/tablon.php?ini=148&pag=15"])


if __name__ == "__main__":
    unittest.main()
