import unittest

from municipio.adapters.balazote import BalazoteAyuntamientoAdapter, parse_board_page


def board_page(notices, selected="0", pages=2):
    rows = "".join(
        f'<tr><td><a href="https://balazote.sedipualba.es/tablondeanuncios/anuncio.aspx?id={ident}">'
        f'<img alt="{title}"></a></td><td><span id="ctl_lblFecha">{dates}</span></td><td>{title}</td></tr>'
        for ident, title, dates in notices
    )
    options = "".join(
        f'<option value="{number}"{" selected=\"selected\"" if str(number) == selected else ""}>Página {number + 1} de {pages}</option>'
        for number in range(pages)
    )
    return (
        '<form><input type="hidden" name="__VIEWSTATE" value="state">'
        '<select id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios" '
        'name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">'
        + options + '</select></form><table class="gridview"><tr><th>Fecha</th><th>Anuncio</th></tr>'
        + rows + '</table>'
    )


class Response:
    def __init__(self, text, url):
        self.text = text
        self.content = text.encode()
        self.url = url

    def raise_for_status(self):
        return None


class Session:
    def __init__(self):
        self.headers = {}
        self.posts = []
        self.gets = []
        self.first = board_page([
            ("101", "CONVOCATORIA DE EMPLEO MUNICIPAL", "02/12/2026 - 31/12/2026"),
        ])
        self.second = board_page([
            ("100", "ANUNCIO DE INFORMACIÓN PÚBLICA", "01/12/2026 - 31/12/2026"),
        ], selected="1")

    def get(self, url, timeout=40):
        self.gets.append(url)
        if url.endswith("default.aspx"):
            return Response(self.first, url)
        if url.endswith("tablon_rss.aspx"):
            return Response(
                '<rss><channel><item><title>ANUNCIO DE INFORMACIÓN PÚBLICA</title>'
                '<link>https://balazote.sedipualba.es/tablondeanuncios/anuncio.aspx?id=100</link>'
                '</item></channel></rss>', url)
        if url.endswith("/anuncios/"):
            return Response('<div class="elementor-accordion-item">'
                '<div class="elementor-tab-title"><a class="elementor-accordion-title">CINE DE VERANO</a></div>'
                '<div class="elementor-tab-content"><p>Acto municipal.</p></div></div>', url)
        if "id=101" in url:
            return Response('<div id="contenido"><h2>CONVOCATORIA DE EMPLEO MUNICIPAL</h2>'
                '<p>Expuesto actualmente desde el día 02/12/2026</p><p>Código de anuncio: 101</p>'
                '<div class="adjunto" data-clickable-url="documento.aspx?id=555&amp;modo=abrir">'
                '<div class="adjunto-titulo">Bases de la convocatoria</div></div></div>', url)
        return Response('<div id="contenido"><h2>ANUNCIO DE INFORMACIÓN PÚBLICA</h2>'
                        '<p>Código de anuncio: 100</p></div>', url)

    def post(self, url, data, timeout=40):
        self.posts.append((url, data))
        return Response(self.second, url)


class BalazoteAdapterTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_explicit_dates(self):
        rows, page_values, _ = parse_board_page(board_page([
            ("101", "CONVOCATORIA DE EMPLEO MUNICIPAL", "02/12/2026 - 31/12/2026")
        ]))
        self.assertEqual(page_values, ["0", "1"])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "CONVOCATORIA DE EMPLEO MUNICIPAL")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-31")

    def test_reader_visits_archive_page_and_unions_all_notices(self):
        adapter = BalazoteAyuntamientoAdapter("balazote")
        adapter.session = Session()
        result = adapter.read_anuncios("https://balazote.sedipualba.es/tablondeanuncios/default.aspx")
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios if row.get("documento_id")}, {"100", "101"})
        self.assertTrue(any(row["titulo"] == "CINE DE VERANO" for row in result.anuncios))
        employment = next(row for row in result.anuncios if row["documento_id"] == "101")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-02")
        self.assertEqual(employment["codigo_anuncio"], "101")
        self.assertEqual(employment["adjuntos"][0]["titulo"], "Bases de la convocatoria")
        self.assertEqual(len(adapter.session.posts), 1)


if __name__ == "__main__":
    unittest.main()
