import unittest

from municipio.adapters.penas_de_san_pedro import (
    BOARD,
    RSS,
    WP_ANNOUNCEMENTS,
    PenasDeSanPedroAyuntamientoAdapter,
    parse_board,
    parse_municipal_archive,
    parse_rss,
    _municipal_post_details,
)


BOARD_FIXTURE = '''<div id="ctl00_ctl00_cphM_cph_pnlAnuncios"><table><tbody>
<tr><td><a href="anuncio.aspx?id=81"><img alt="Convocatoria de empleo público" /></a></td><td><span>02/03/2024</span></td></tr>
</tbody></table></div>'''
RSS_FIXTURE = '''<?xml version="1.0"?><rss><channel><item>
<title>Convocatoria de empleo público</title>
<link>https://penasdesanpedro.sedipualba.es/tablondeanuncios/anuncio.aspx?id=81</link>
<pubDate>Sat, 02 Mar 2024 00:00:00 GMT</pubDate></item></channel></rss>'''
WP_PAGE_1 = '''<table><tr><td><a href="https://penasdesanpedro.es/aviso-a/">Bando de fiestas</a></td></tr></table>
<a class="next" href="https://penasdesanpedro.es/anuncios/page/2/">Siguiente »</a>'''
WP_PAGE_2 = '''<table><tr><td><a href="https://penasdesanpedro.es/actualizacion-de-datos-catastrales/">Actualización de datos catastrales</a></td></tr></table>'''
DETAIL = '''<h2>Convocatoria de empleo público</h2><span id="x_lblCodigo">Código de anuncio: 81</span>
<div class="fechas-exposicion">Expuesto actualmente desde el día 02/03/2024 - 15/03/2024</div>
<div id="ctl00_ctl00_cphM_cph_pnlAnuncio"><div>Convocatoria municipal</div></div>'''


class PenasDeSanPedroAdapterTests(unittest.TestCase):
    def test_notice_parser_keeps_non_urbanism_and_documented_date(self):
        rows = parse_board(BOARD_FIXTURE, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-03-02")

    def test_rss_and_board_deduplicate_by_stable_notice_id(self):
        self.assertEqual(parse_board(BOARD_FIXTURE)[0]["id"], parse_rss(RSS_FIXTURE)[0]["id"])

    def test_municipal_archive_pagination_is_followed_and_union_returned(self):
        second = "https://penasdesanpedro.es/anuncios/page/2/"
        calls = []
        payload = {
            BOARD: BOARD_FIXTURE,
            RSS: RSS_FIXTURE,
            "https://penasdesanpedro.sedipualba.es/tablondeanuncios/anuncio.aspx?id=81": DETAIL,
            WP_ANNOUNCEMENTS: WP_PAGE_1,
            second: WP_PAGE_2,
            "https://penasdesanpedro.es/aviso-a/": "<h1>Bando de fiestas</h1>",
            "https://penasdesanpedro.es/actualizacion-de-datos-catastrales/": "<h1>Actualización</h1>",
        }

        def fetch(url):
            calls.append(url)
            return payload[url]

        adapter = PenasDeSanPedroAyuntamientoAdapter(config={"fetch": fetch})
        result = adapter.read_anuncios(BOARD)
        titles = {row["titulo"] for row in result.anuncios}
        self.assertIn("Convocatoria de empleo público", titles)
        self.assertIn("Bando de fiestas", titles)
        self.assertIn("Actualización de datos catastrales", titles)
        self.assertIn(second, calls)
        self.assertFalse(result.truncated)

    def test_archive_parser_exposes_next_page(self):
        rows, next_page = parse_municipal_archive(WP_PAGE_1, WP_ANNOUNCEMENTS)
        self.assertEqual(rows[0]["titulo"], "Bando de fiestas")
        self.assertEqual(next_page, "https://penasdesanpedro.es/anuncios/page/2/")

    def test_explicit_spanish_publication_date_is_normalized(self):
        row = {"url": "https://penasdesanpedro.es/actualizacion-de-datos-catastrales/"}
        detail = '<main><div class="content hentry"><h1 class="entry-title">Aviso</h1><p>Peñas de San Pedro a 6 de Junio de 2016.</p></div></main>'
        parsed = _municipal_post_details(detail, row)
        self.assertEqual(parsed["fecha_publicacion"], "2016-06-06")
        self.assertIn("6 de Junio de 2016", parsed["descripcion"])


if __name__ == "__main__":
    unittest.main()
