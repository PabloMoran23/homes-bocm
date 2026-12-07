import unittest

from municipio.adapters.cabrales import BOARD, parse_list


class CabralesParserTests(unittest.TestCase):
    def test_non_urban_notice_is_retained_and_dates_are_iso(self):
        html = '''<table><tr><td><a href="/tablondeanuncios/anuncio.aspx?id=123"><img alt="INCIDENCIAS TDT"></a></td><td>17/11/2026 - 04/12/2026</td><td>INCIDENCIAS TDT</td></tr></table>'''
        rows, _ = parse_list(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "INCIDENCIAS TDT")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-17")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-04")

    def test_next_page_is_discovered(self):
        html = '''<table><tr><td><a href="/tablondeanuncios/anuncio.aspx?id=124"><img alt="BANDO"></a></td><td>01/01/2026 - 02/01/2026</td><td>BANDO</td></tr></table><a href="?page_index=2">Siguiente</a>'''
        rows, next_urls = parse_list(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(next_urls, ["https://cabrales.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx?page_index=2"])


if __name__ == "__main__":
    unittest.main()
