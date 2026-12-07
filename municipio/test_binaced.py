import unittest

from municipio.adapters.binaced import (
    MUNICIPAL_BOARD,
    parse_municipal_listing,
    parse_notice_detail,
    parse_sedipualba_listing,
    walk_municipal_pages,
)


class BinacedNoticeParserTests(unittest.TestCase):
    def test_sedipualba_includes_non_urbanism_and_explicit_date(self):
        page = '''<table><tr><td></td><td>01/12/2026 - 06/12/2026</td><td><a href="/tablondeanuncios/anuncio.aspx?id=84262">Convocatoria de empleo de bibliotecaria</a></td></tr></table>'''
        rows = parse_sedipualba_listing(page)
        self.assertEqual(len(rows), 1)
        self.assertIn("empleo", rows[0]["titulo"].lower())
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(rows[0]["url"], "https://binaced.sedipualba.es/tablondeanuncios/anuncio.aspx?id=84262")

    def test_municipal_notice_pagination_visits_every_page(self):
        first = '''<div class="card"><span class="card-body">domingo, 3 noviembre 2024 <a href="/tabl%C3%B3n-de-anuncios/-/asset_publisher/x/content/id/11">Aviso de corte de agua</a><span class="categories"><span class="category">Ayuntamiento</span></span></span></div><a href="?page=2">Siguiente</a>'''
        second = '''<div><a href="/tabl%C3%B3n-de-anuncios/-/asset_publisher/x/content/id/12">Fiestas de invierno</a></div>'''
        pages = {MUNICIPAL_BOARD: first, MUNICIPAL_BOARD + "?page=2": second}
        rows, visited, truncated = walk_municipal_pages(MUNICIPAL_BOARD, pages.__getitem__)
        self.assertEqual(len(rows), 2)
        self.assertEqual(visited, list(pages))
        self.assertFalse(truncated)
        self.assertNotEqual(rows[0]["id"], rows[1]["id"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-11-03")
        self.assertEqual(rows[0]["categoria"], "Ayuntamiento")

    def test_detail_keeps_only_explicit_exposure_dates_and_attachments(self):
        html = '''<h1>Acuerdo de pleno</h1><p>Expuesto anteriormente desde el día 25/11/2026 al 01/12/2026</p><a href="/docs/acuerdo.pdf">Acuerdo</a>'''
        result = parse_notice_detail(html, "https://binaced.sedipualba.es/tablondeanuncios/anuncio.aspx?id=1", "sedipualba")
        self.assertEqual(result["fecha_publicacion"], "2026-11-25")
        self.assertEqual(result["fecha_fin"], "2026-12-01")
        self.assertEqual(result["adjuntos"][0]["url"], "https://binaced.sedipualba.es/docs/acuerdo.pdf")


if __name__ == "__main__":
    unittest.main()
