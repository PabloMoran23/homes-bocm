import unittest
from municipio.adapters.la_gineta import _page_rows, parse_notice_detail


class LaGinetaParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '''<table><tr><td>12/03/2025 - 30/03/2025</td><td>
        <a class="seleccionar-enlace" href="/tablondeanuncios/anuncio.aspx?id=123">
        <img alt="BANDO INFORMATIVO DE CORTE DE AGUA"></a></td></tr></table>'''
        rows = _page_rows(page, "https://lagineta.sedipualba.es/tablondeanuncios/default.aspx")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO INFORMATIVO DE CORTE DE AGUA")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-03-12")
        self.assertEqual(rows[0]["fecha_fin"], "2025-03-30")

    def test_rows_from_multiple_pages_are_independent_and_stable(self):
        base = "https://lagineta.sedipualba.es/tablondeanuncios/default.aspx"
        page1 = '<a class="seleccionar-enlace" href="anuncio.aspx?id=10"><img alt="Aviso"></a>'
        page2 = '<a class="seleccionar-enlace" href="anuncio.aspx?id=20"><img alt="Ordenanza"></a>'
        first = _page_rows(page1, base)
        second = _page_rows(page2, base)
        union = {row["id"]: row for row in first + second}
        self.assertEqual(len(union), 2)
        self.assertNotEqual(first[0]["id"], second[0]["id"])
        self.assertEqual(union[second[0]["id"]]["titulo"], "Ordenanza")

    def test_explicit_publication_date_in_detail(self):
        detail = '<html><h2>Aviso</h2><p>Expuesto actualmente desde el día 04/02/2025</p></html>'
        self.assertEqual(parse_notice_detail(detail, "https://lagineta.sedipualba.es/x")["fecha_publicacion"], "2025-02-04")


if __name__ == "__main__":
    unittest.main()
