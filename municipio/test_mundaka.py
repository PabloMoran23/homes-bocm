import unittest

from municipio.adapters.mundaka import MundakaAyuntamientoAdapter


class MundakaParserTests(unittest.TestCase):
    def test_sitemap_index_and_multiple_pages(self):
        xml = '''<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <sitemap><loc>https://www.mundaka.eus/sitemap-noticias.xml</loc></sitemap>
        </sitemapindex>'''
        children, pages = MundakaAyuntamientoAdapter.parse_sitemap(xml)
        self.assertEqual(children, ["https://www.mundaka.eus/sitemap-noticias.xml"])
        self.assertEqual(pages, [])
        page_xml = '''<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <url><loc>https://www.mundaka.eus/es-ES/Noticias/Paginas/20260102-pleno.aspx</loc></url>
          <url><loc>https://www.mundaka.eus/es-ES/Noticias/Paginas/20260103-autobus.aspx</loc></url>
        </urlset>'''
        children, pages = MundakaAyuntamientoAdapter.parse_sitemap(page_xml)
        self.assertEqual(children, [])
        self.assertEqual(len(pages), 2)

    def test_non_urbanism_notice_is_preserved(self):
        html = '''<html><head><title>Ayuntamiento - noticia</title></head><body>
        <main id="main-content"><h1>Autobús para el concierto</h1><p>Servicio municipal especial.</p></main>
        </body></html>'''
        row = MundakaAyuntamientoAdapter.parse_article(
            html, "https://www.mundaka.eus/es-ES/Noticias/Paginas/20260102-autobus.aspx"
        )
        self.assertEqual(row["titulo"], "Autobús para el concierto")
        self.assertEqual(row["fecha_publicacion"], "2026-01-02")
        self.assertIn("Servicio municipal", row["descripcion"])


if __name__ == "__main__":
    unittest.main()
