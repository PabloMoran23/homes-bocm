import unittest

from municipio.adapters.els_hostalets_de_pierola import HostaletsDePierolaAdapter


class HostaletsNoticeParserTests(unittest.TestCase):
    def test_rss_includes_non_urbanism_notice_and_date(self):
        xml = b'''<?xml version="1.0" encoding="UTF-8"?>
        <rss xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">
          <channel><opensearch:totalResults>1</opensearch:totalResults><item>
            <title>Convocatoria de sesion ordinaria del Ple</title>
            <link>https://tauler.seu-e.cat/detall?idEns=816290004&amp;idEdicte=31415</link>
            <description>EDICTE</description><dc:date>2026-03-04T23:00:00Z</dc:date>
          </item></channel></rss>'''
        rows, total = HostaletsDePierolaAdapter._parse_rss(xml)
        self.assertEqual(total, 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "hostalets-et-31415")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertIn("Ple", rows[0]["titulo"])

    def test_archive_follows_next_page_and_keeps_non_urbanism(self):
        page1 = '''<link rel="next" href="/temes/anuncis-oficials/page/2/">
          <div class="td_module_wrap"><h3 class="entry-title"><a href="/avis-general/">Avís de tall d'aigua</a></h3>
          <time class="entry-date" datetime="2026-02-01T10:00:00+00:00">1 febrer 2026</time></div>'''
        page2 = '''<div class="td_module_wrap"><h3 class="entry-title"><a href="/urbanisme/">Aprovació inicial del POUM</a></h3></div>'''
        rows1, next_url = HostaletsDePierolaAdapter._parse_archive(page1, "https://elshostaletsdepierola.cat/temes/anuncis-oficials/")
        rows2, next2 = HostaletsDePierolaAdapter._parse_archive(page2, next_url)
        self.assertEqual(next_url, "https://elshostaletsdepierola.cat/temes/anuncis-oficials/page/2/")
        self.assertIsNone(next2)
        self.assertEqual(len(rows1 + rows2), 2)
        self.assertEqual(rows1[0]["fecha_publicacion"], "2026-02-01")
        self.assertEqual(rows1[0]["titulo"], "Avís de tall d'aigua")
        self.assertTrue(rows1[0]["id"].startswith("hostalets-web-"))

    def test_project_inventory_preserves_source_links_without_coordinates(self):
        source = '''<strong>PROJECTES</strong>
          <a href="https://drive.google.com/drive/folders/abc">2026CT24 Voreres municipals</a>
          <strong>PLANEJAMENT</strong>
          <a href="https://drive.google.com/file/d/xyz">MPPU Camp de la Serra</a>'''
        rows = HostaletsDePierolaAdapter.parse_projects(source)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["expediente"], "2026CT24")
        self.assertEqual(rows[0]["url_documento"], "https://drive.google.com/drive/folders/abc")
        self.assertEqual(rows[1]["tipo"], "planejament_urbanistic")
        self.assertIsNone(rows[0]["lat"])
        self.assertIsNone(rows[0]["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
