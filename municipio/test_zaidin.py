import unittest

from municipio.adapters.zaidin import BOARD, RSS, ZaidinAyuntamientoAdapter, parse_list_page, parse_rss


def item(ident, title, dates):
    return f'''<table><tr><td><a href="https://zaidin.sedipualba.es/tablondeanuncios/anuncio.aspx?id={ident}"><img alt="{title}"></a></td><td><span id="lblFecha">{dates}</span></td></tr></table>'''


class ZaidinTests(unittest.TestCase):
    def test_non_urban_notice_and_explicit_dates(self):
        rows, _ = parse_list_page(item("7", "Convocatoria de Juez de Paz", "04/12/2026 - 24/12/2026"))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de Juez de Paz")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-24")

    def test_reader_follows_pages_and_unions_rss(self):
        first = item("7", "Acta del Pleno", "01/12/2026 - 10/12/2026") + '<a rel="next" href="?page=2">Siguiente</a>'
        second = item("8", "Convocatoria de empleo público", "02/12/2026 - 12/12/2026")
        rss = '''<rss><channel><item><title>Acta del Pleno</title><link>https://zaidin.sedipualba.es/tablondeanuncios/anuncio.aspx?id=7</link><pubDate>Tue, 01 Dec 2026 00:00:00 GMT</pubDate></item><item><title>Subvenciones municipales</title><link>https://zaidin.sedipualba.es/tablondeanuncios/anuncio.aspx?id=9</link><pubDate>Wed, 02 Dec 2026 00:00:00 GMT</pubDate></item></channel></rss>'''
        detail = '<h2>Notice title</h2><span id="ctl_lblCodigo">Código de anuncio: 7</span>'
        pages = {BOARD: first, "https://zaidin.sedipualba.es/tablondeanuncios/?page=2": second,
                 RSS: rss}
        def fetch(url):
            if url in pages: return pages[url]
            return detail
        result = ZaidinAyuntamientoAdapter().read_anuncios(BOARD, fetch=fetch)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"7", "8", "9"})
        self.assertEqual(len({row["id"] for row in result.anuncios}), 3)

    def test_rss_empty_is_parseable(self):
        self.assertEqual(parse_rss("<rss><channel /></rss>"), [])


if __name__ == "__main__":
    unittest.main()
