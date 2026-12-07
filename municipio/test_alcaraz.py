import unittest

from municipio.adapters.alcaraz import parse_archive, parse_rss


class AlcarazNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        html = '''<table><tr><th>Fecha Anuncio</th></tr>
        <tr><td>01/02/2026 - 15/02/2026</td><td><a href="anuncio.aspx?id=123">Bases convocatoria bolsa auxiliar</a></td></tr></table>'''
        rows, next_page = parse_archive(html)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bases convocatoria bolsa auxiliar")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-01")
        self.assertEqual(rows[0]["fecha_fin"], "2026-02-15")
        self.assertEqual(rows[0]["url"], "https://alcaraz.sedipualba.es/tablondeanuncios/anuncio.aspx?id=123")

    def test_archive_pagination_link_is_returned(self):
        page1 = '''<table><tr><td>01/01/2026 - 10/01/2026</td><td><a href="anuncio.aspx?id=1">Aviso</a></td></tr></table>
        <a href="default.aspx?pub=false&amp;pagina=2">Siguiente</a>'''
        page2 = '''<table><tr><td>02/01/2026 - 11/01/2026</td><td><a href="anuncio.aspx?id=2">Acta de pleno</a></td></tr></table>'''
        first, next_url = parse_archive(page1)
        second, end = parse_archive(page2, next_url)
        self.assertEqual(next_url, "https://alcaraz.sedipualba.es/tablondeanuncios/default.aspx?pub=false&pagina=2")
        self.assertEqual(len(first + second), 2)
        self.assertIsNone(end)

    def test_rss_explicit_publication_date(self):
        rss = '''<rss><channel><item><title>Bando</title><link>https://alcaraz.sedipualba.es/tablondeanuncios/anuncio.aspx?id=5</link><pubDate>Fri, 20 Nov 2026 00:00:00 GMT</pubDate></item></channel></rss>'''
        row, = parse_rss(rss)
        self.assertEqual(row["fecha_publicacion"], "2026-11-20")


if __name__ == "__main__":
    unittest.main()
