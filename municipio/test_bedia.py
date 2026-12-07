import unittest
from unittest.mock import patch

from municipio.adapters import bedia


class BediaNoticeParserTests(unittest.TestCase):
    def test_non_urban_notice_keeps_original_category_dates_and_attachment(self):
        url = "https://www.bedia.biz/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/20261118-anuncio-01.aspx"
        html = """
        <html><body><h1>Aprobación provisional de las modificaciones de la Ordenanza fiscal ICVTM</h1>
        <div>Contenido de la página Remitente: Ayuntamiento de Bedia Categoría: Hacienda
        Tiempo de vigencia: 18/11/2026 - 31/12/2026 Edicto o anuncio: aprobación fiscal
        <a href="https://www.bedia.biz/TablonDocumentos/ordenanza.pdf">Ordenanza (pdf)</a>
        </div></body></html>
        """
        row = bedia.parse_notice(html, url)
        self.assertEqual(row["categoria"], "Hacienda")
        self.assertEqual(row["fecha_publicacion"], "2026-11-18")
        self.assertEqual(row["fecha_fin"], "2026-12-31")
        self.assertEqual(row["adjuntos"][0]["url"], "https://www.bedia.biz/TablonDocumentos/ordenanza.pdf")
        self.assertTrue(row["id"].startswith("bedia-notice-"))

    def test_basque_official_mirror_has_stable_same_notice_id(self):
        spanish_url = "https://www.bedia.biz/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/20261118-anuncio-01.aspx"
        basque_url = "https://www.bedia.biz/eu-ES/Izapideak/tablonanuncios/ayuntamiento/Orriak/20261118-anuncio-01.aspx"
        html = "<h3 class='ms-WPTitle'>Iragarki fiskala</h3><div>Kategoria: Ogasuna Indarraldia: 2026/11/18 - 2026/12/31 Ediktu edo iragarkia: testua</div>"
        spanish = bedia.parse_notice(html.replace("Kategoria", "Categoría").replace("Ogasuna", "Hacienda").replace("Indarraldia", "Tiempo de vigencia").replace("2026/11/18", "18/11/2026").replace("2026/12/31", "31/12/2026").replace("Ediktu edo iragarkia", "Edicto o anuncio"), spanish_url)
        basque = bedia.parse_notice(html, basque_url)
        self.assertEqual(spanish["id"], basque["id"])
        self.assertEqual(basque["categoria"], "Ogasuna")
        self.assertEqual(basque["fecha_publicacion"], "2026-11-18")

    def test_reads_all_sitemap_pages_and_deduplicates_listing_records(self):
        first = "https://www.bedia.biz/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/20261118-anuncio-01.aspx"
        second = "https://www.bedia.biz/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/20261118-anuncio-02.aspx"
        pages = {
            bedia.SITEMAP: '<sitemapindex><sitemap><loc>https://www.bedia.biz/map-1.xml</loc></sitemap><sitemap><loc>https://www.bedia.biz/map-2.xml</loc></sitemap></sitemapindex>',
            "https://www.bedia.biz/map-1.xml": f"<urlset><url><loc>{first}</loc></url></urlset>",
            "https://www.bedia.biz/map-2.xml": f"<urlset><url><loc>{second}</loc></url></urlset>",
            first: '<html><body><h1>Ordenanza fiscal</h1><p>Contenido de la página Categoría: Hacienda Tiempo de vigencia: 01/11/2026 - 30/11/2026</p></body></html>',
            second: '<html><body><h1>Proceso selectivo</h1><p>Contenido de la página Categoría: Empleo Tiempo de vigencia: 02/11/2026 - 15/11/2026</p></body></html>',
        }

        def fake_request(url, **kwargs):
            return pages[url]

        adapter = bedia.BediaAyuntamientoAdapter("bedia")
        with patch.object(bedia, "LIST_PAGES", ()), patch.object(bedia, "_request", side_effect=fake_request):
            result = adapter.read_anuncios(
                "https://www.bedia.biz/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/default.aspx"
            )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Hacienda", "Empleo"})
        self.assertFalse(result.truncated)
        self.assertIn("https://www.bedia.biz/map-2.xml", adapter.last_pages_visited)
        self.assertGreater(result.clicks, 1)


if __name__ == "__main__":
    unittest.main()
