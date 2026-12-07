import unittest

from municipio.adapters.arroniz import (
    MUNICIPAL_BOARD,
    parse_municipal_page,
    parse_sede_page,
    municipal_page_urls,
)


class ArronizParserTests(unittest.TestCase):
    def test_municipal_job_notice_is_retained_and_date_is_iso(self):
        html = '''<html><div class="row"><a class="box-doc" href="/documents/42_oferta.pdf">
          <div class="title-doc"><span>06 Marzo 2026</span><br/>Se busca auxiliar administrativo</div>
        </a></div></html>'''
        rows = parse_municipal_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Se busca auxiliar administrativo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-06")
        self.assertEqual(rows[0]["url"], "https://www.arroniz.org/documents/42_oferta.pdf")

    def test_municipal_archive_pagination_is_discovered(self):
        html = '''<a href="/es/ayuntamiento/tablon-de-anuncios.html?page=1">1</a>
          <a href="/es/ayuntamiento/tablon-de-anuncios.html?page=2">2</a>
          <a href="/es/ayuntamiento/tablon-de-anuncios.html?page=3">3</a>'''
        urls = municipal_page_urls(html, MUNICIPAL_BOARD)
        self.assertEqual(urls, [MUNICIPAL_BOARD] + [MUNICIPAL_BOARD + f"?page={i}" for i in (2, 3)])

    def test_sedipualba_list_carries_original_exposure_dates_and_page_count(self):
        html = '''<table><tr><td><a href="https://arroniz.sedipualba.es/tablondeanuncios/anuncio.aspx?id=12">ver</a></td>
          <td><span>04/12/2026 - 18/12/2026</span></td><td>APROBACIÓN INICIAL MODIFICACIÓN PRESUPUESTARIA</td></tr></table>
          <select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"><option>Página 1 de 3</option>
          <option>Página 2 de 3</option><option>Página 3 de 3</option></select>'''
        rows, pages = parse_sede_page(html)
        self.assertEqual(pages, 3)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-18")
        self.assertEqual(rows[0]["documento_id"], "12")


if __name__ == "__main__":
    unittest.main()
