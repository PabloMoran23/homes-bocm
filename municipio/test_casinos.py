import unittest

from municipio.adapters.casinos import parse_listing


class CasinosListingTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_original_dates(self):
        page = '''<select name="page"><option value="0">Pàgina 1 de 1</option></select>
        <table class="gridview"><tr><th></th><th>Data</th><th>Anunci</th></tr>
        <tr><td><a href="anuncio.aspx?id=45">detail</a></td><td>24/5/2022</td>
        <td><a href="anuncio.aspx?id=45">Oferta de Empleo Público</a></td></tr></table>'''
        rows, options, _ = parse_listing(page)
        self.assertEqual(options, ["0"])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Oferta de Empleo Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2022-05-24")
        self.assertIsNone(rows[0]["fecha_fin"])

    def test_paged_archive_exposes_every_page_token(self):
        page = '''<select name="page"><option selected value="0">Pàgina 1 de 2</option>
        <option value="1">Pàgina 2 de 2</option></select><table class="gridview">
        <tr><th></th><th>Data</th><th>Anunci</th></tr>
        <tr><td><a href="anuncio.aspx?id=11">detail</a></td><td>1/2/2024 - 15/2/2024</td>
        <td><a href="anuncio.aspx?id=11">Aprobación inicial del presupuesto</a></td></tr></table>'''
        rows, options, _ = parse_listing(page)
        self.assertEqual(options, ["0", "1"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-02-01")
        self.assertEqual(rows[0]["fecha_fin"], "2024-02-15")


if __name__ == "__main__":
    unittest.main()
