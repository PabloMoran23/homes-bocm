import unittest

from municipio.adapters.cornella_del_terri import parse_page


class CornellaDelTerriParserTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_bop_identity(self):
        html = '''<div class="hungryfeed_item"><a href="https://ssl4.ddgi.cat/bopV1/pdf/2026/198/202619808768.pdf">Delegació de funcions d'Alcaldia</a><div class="hungryfeed_item_description">Exercici: 2026 Bop: 198-0 Edicte: 8768 AJUNTAMENT DE CORNELLÀ DEL TERRI - Delegació de funcions d'Alcaldia</div></div>'''
        rows, next_page = parse_page(html, "https://cornelladelterri.cat/seu-electronica/edictes-bop/")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertIn("Delegació", rows[0]["titulo"])
        self.assertEqual(rows[0]["expediente"], "8768")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_follows_exposed_pagination_link(self):
        html = '''<div class="hungryfeed_item"><a href="https://ssl4.ddgi.cat/a.pdf">Avís inicial</a><div class="hungryfeed_item_description">Edicte: 11</div></div><a class="next" href="?paged=2">Next</a>'''
        rows, next_page = parse_page(html, "https://cornelladelterri.cat/seu-electronica/edictes-bop/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(next_page, "https://cornelladelterri.cat/seu-electronica/edictes-bop/?paged=2")


if __name__ == "__main__":
    unittest.main()
