import unittest

from municipio.adapters.caparroso import archive_page_values, parse_board_page, parse_detail, parse_legacy_archive


class CaparrosoParserTest(unittest.TestCase):
    def test_non_urbanism_notice_preserves_title_dates_and_identity(self):
        page = '''<div id="ctl00_ctl00_cphM_cph_pnlAnuncios"><table><tr>
          <td><a href="anuncio.aspx?id=28220"><img alt="Edicto Pago de tasas comunales" /></a></td>
          <td>05/11/2026 - 17/12/2026</td><td>Edicto Pago de tasas comunales</td>
        </tr></table></div>'''
        rows, next_page = parse_board_page(page, "https://sedeelectronica.caparroso.es/tablondeanuncios/")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "caparroso-sedipualba-28220")
        self.assertEqual(rows[0]["titulo"], "Edicto Pago de tasas comunales")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-05")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-17")

    def test_list_pagination_is_followed_and_second_page_is_parsed(self):
        first = '''<div id="ctl00_ctl00_cphM_cph_pnlAnuncios"><table><tr>
          <td><a href="anuncio.aspx?id=1"></a></td><td>01/02/2026 - 01/03/2026</td><td>Primero</td>
        </tr></table></div><a rel="next" href="?page=2">Siguiente</a>'''
        second = '''<div id="ctl00_ctl00_cphM_cph_pnlAnuncios"><table><tr>
          <td><a href="anuncio.aspx?id=2"></a></td><td>02/02/2026 - 02/03/2026</td><td>Segundo</td>
        </tr></table></div>'''
        first_rows, next_page = parse_board_page(first, "https://sedeelectronica.caparroso.es/tablondeanuncios/")
        second_rows, final_page = parse_board_page(second, next_page)
        self.assertEqual(next_page, "https://sedeelectronica.caparroso.es/tablondeanuncios/?page=2")
        self.assertEqual([r["id"] for r in first_rows + second_rows],
                         ["caparroso-sedipualba-1", "caparroso-sedipualba-2"])
        self.assertIsNone(final_page)

    def test_detail_and_legacy_archive_keep_official_links(self):
        detail = '''<p>Código de anuncio: 123</p><p>Sello de tiempo 04/12/2026 12:57</p>
          <a href="documento.aspx?id=88&modo=guardar">Bases</a>'''
        rec = parse_detail(detail, "https://sedeelectronica.caparroso.es/tablondeanuncios/anuncio.aspx?id=123",
                           {"id": "caparroso-sedipualba-123", "titulo": "Convocatoria"})
        self.assertEqual(rec["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rec["adjuntos"][0]["url"],
                         "https://sedeelectronica.caparroso.es/tablondeanuncios/documento.aspx?id=88&modo=guardar")
        archive = '''<main><article><h2><a href="/anuncios/aviso/">Aviso de publicación</a></h2></article></main>'''
        rows, _ = parse_legacy_archive(archive, "https://caparroso.animsa.es/anuncios/")
        self.assertEqual(rows[0]["url"], "https://caparroso.animsa.es/anuncios/aviso/")

    def test_expired_archive_page_selector_exposes_every_page(self):
        html = '''<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">
          <option value="0" selected="selected">Página 1 de 2</option>
          <option value="1">Página 2 de 2</option></select>'''
        self.assertEqual(archive_page_values(html), ["0", "1"])


if __name__ == "__main__":
    unittest.main()
