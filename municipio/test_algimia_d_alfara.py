import unittest

from municipio.adapters.algimia_d_alfara import parse_detail, parse_listing, parse_rss


class AlgimiaNoticeParserTests(unittest.TestCase):
    def test_non_urbanism_notice_and_dates(self):
        page = '''<table class="gridview"><tr><td><a title="Convocatoria de empleo"
        href="anuncio.aspx?id=123">Convocatoria de empleo</a></td><td>
        <span>03/02/2025 - 10/03/2025</span></td></tr></table>'''
        rows, pages = parse_listing(page)
        self.assertEqual(pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "sedipualba-46030-anuncio-123")
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-02-03")
        self.assertEqual(rows[0]["fecha_fin"], "2025-03-10")

    def test_pagination_collects_each_exposed_result_page(self):
        page_one = '''<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">
        <option selected="selected" value="0">Página 1 de 2</option><option value="1">Página 2 de 2</option>
        </select><table class="gridview"><tr><td><a href="anuncio.aspx?id=101">Bando</a></td>
        <td>01/01/2025 - 10/01/2025</td></tr></table>'''
        page_two = '''<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">
        <option value="0">Página 1 de 2</option><option selected="selected" value="1">Página 2 de 2</option>
        </select><table class="gridview"><tr><td><a href="anuncio.aspx?id=102">Convocatoria de empleo</a></td>
        <td>02/01/2025 - 11/01/2025</td></tr></table>'''
        first_rows, values = parse_listing(page_one)
        second_rows, values2 = parse_listing(page_two)
        self.assertEqual(values, ["0", "1"])
        self.assertEqual(values2, ["0", "1"])
        self.assertEqual({row["id"] for row in first_rows + second_rows},
                         {"sedipualba-46030-anuncio-101", "sedipualba-46030-anuncio-102"})

    def test_rss_and_detail_metadata(self):
        rss = '''<rss><channel><item><title>Aviso general</title>
        <link>https://algimiadealfara.sede.dival.es/tablondeanuncios/anuncio.aspx?id=25</link>
        <pubDate>Mon, 03 Feb 2025 00:00:00 GMT</pubDate></item></channel></rss>'''
        self.assertEqual(parse_rss(rss)[0]["fecha_publicacion"], "2025-02-03")
        detail = '''<div id="contenido"><div id="leer"><div class="fechas-exposicion">Expuesto actualmente desde el día 03/02/2025</div>
        <h2>Aviso general</h2><span id="x_lblCodigo">Código de anuncio: 25</span>
        <div style="padding: 10px; background: #fff"><p>Información pública</p></div>
        <div class="adjunto"><div class="adjunto-titulo">Bases</div><a href="documento.aspx?id=9">Descargar</a></div>
        <span id="x_lblFechaHoraSello">03/02/2025 12:00</span></div></div>'''
        parsed = parse_detail(detail, "https://algimiadealfara.sede.dival.es/tablondeanuncios/anuncio.aspx?id=25")
        self.assertEqual(parsed["expediente"], "25")
        self.assertEqual(parsed["descripcion"], "Información pública")
        self.assertEqual(parsed["fecha_publicacion"], "2025-02-03")
        self.assertEqual(parsed["adjuntos"][0]["url"],
                         "https://algimiadealfara.sede.dival.es/tablondeanuncios/documento.aspx?id=9")


if __name__ == "__main__":
    unittest.main()
