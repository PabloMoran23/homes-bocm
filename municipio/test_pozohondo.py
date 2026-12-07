import unittest

from municipio.adapters.pozohondo import parse_listing, parse_rss


class PozohondoParserTests(unittest.TestCase):
    def test_listing_keeps_non_urban_notice(self):
        html = '''<table><tr data-clickable-url="/tablondeanuncios/anuncio.aspx?id=12">
        <td><div class="anuncio-ts">21/05/2026</div><div class="anuncio-titulo">BANDO DE ALCALDÍA limpieza parcelas</div></td>
        </tr></table>'''
        rows, links = parse_listing(html)
        self.assertEqual([], links)
        self.assertEqual(1, len(rows))
        self.assertEqual("12", rows[0]["documento_id"])
        self.assertEqual("2026-05-21", rows[0]["fecha_publicacion"])

    def test_listing_follows_pagination(self):
        html = '''<a href="?pagina=2">Siguiente</a>
        <tr data-clickable-url="/tablondeanuncios/anuncio.aspx?id=1"><td><div class="anuncio-titulo">Uno</div></td></tr>'''
        rows, links = parse_listing(html)
        self.assertEqual(1, len(rows))
        self.assertEqual(["https://pozohondo.sedipualba.es/tablondeanuncios/default.aspx?pagina=2"], links)

    def test_rss_records_and_dates(self):
        xml = '''<rss><channel><item><title>Aviso</title><link>https://pozohondo.sedipualba.es/tablondeanuncios/anuncio.aspx?id=4</link><pubDate>Tue, 24 Nov 2026 00:00:00 GMT</pubDate></item></channel></rss>'''
        rows = parse_rss(xml)
        self.assertEqual("4", rows[0]["documento_id"])
        self.assertEqual("2026-11-24", rows[0]["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
