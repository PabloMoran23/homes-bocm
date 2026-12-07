import unittest
from unittest.mock import patch

from municipio.adapters.riopar import (
    BOARD_URL, RioparAyuntamientoAdapter, parse_board_page, parse_rss,
)


class RioparParsingTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_dates(self):
        page = '''<table><tr><td><a href="/tablondeanuncios/anuncio.aspx?id=68865">Ver</a></td>
        <td><span>20/03/2026 - 31/12/2026</span></td>
        <td>Aprobación definitiva del Presupuesto General de 2026</td></tr></table>'''
        rows, next_page = parse_board_page(page)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aprobación definitiva del Presupuesto General de 2026")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-20")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-31")

    def test_board_pagination_is_followed_and_deduplicated(self):
        first = '''<table><tr><td><a href="anuncio.aspx?id=1">Ver</a></td><td>01/02/2026 - 03/02/2026</td><td>Bando de fiestas</td></tr></table>
        <a href="default.aspx?page=2">Siguiente</a>'''
        second = '''<table><tr><td><a href="anuncio.aspx?id=2">Ver</a></td><td>01/02/2026 - 03/02/2026</td><td>Ordenanza publicada</td></tr></table>'''
        rss = '<rss><channel></channel></rss>'
        details = {
            "https://riopar.sedipualba.es/tablondeanuncios/anuncio.aspx?id=1": "Bando de fiestas Código de anuncio: 1",
            "https://riopar.sedipualba.es/tablondeanuncios/anuncio.aspx?id=2": "Ordenanza publicada Código de anuncio: 2",
        }
        calls = []
        def fake_fetch(url):
            calls.append(url)
            if "tablon_rss.aspx" in url:
                return rss
            if "page=2" in url:
                return second
            if "anuncio.aspx?id=" in url:
                return details[url]
            return first
        with patch("municipio.adapters.riopar._fetch", side_effect=fake_fetch):
            result = RioparAyuntamientoAdapter("riopar").read_anuncios(BOARD_URL)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertIn("https://riopar.sedipualba.es/tablondeanuncios/default.aspx?page=2", calls)
        self.assertTrue(any("tablon_rss.aspx" in url for url in calls))

    def test_rss_records_are_parsed(self):
        xml = '''<rss><channel><item><title>Aviso</title>
        <link>https://riopar.sedipualba.es/tablondeanuncios/anuncio.aspx?id=45</link>
        <description>Detalle público</description></item></channel></rss>'''
        rows = parse_rss(xml)
        self.assertEqual(rows[0]["id"], "sedipualba-riopar-45")
        self.assertEqual(rows[0]["descripcion"], "Detalle público")


if __name__ == "__main__":
    unittest.main()
