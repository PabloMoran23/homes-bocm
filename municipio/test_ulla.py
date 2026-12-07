import unittest

from municipio.adapters.ulla import BOARD, EDICTES, parse_page


class UllaParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        html = '''<article><p><strong><a href="https://ajulla.org/media/bases.pdf">Aprovació de les bases de la convocatòria</a></strong> dijous 10 de juny del 2021</p></article>'''
        rows = parse_page(html, EDICTES)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2021-06-10")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://ajulla.org/media/bases.pdf")

    def test_multiple_pages_are_parsed_and_ids_are_source_stable(self):
        first = '<p><a href="https://ajulla.org/media/a.pdf">Edicte primer</a> dilluns 1 de gener del 2024</p>'
        second = '<p><a href="https://ajulla.org/media/b.pdf">Edicte segon</a> dimarts 2 de gener del 2024</p>'
        a = parse_page(first, EDICTES)
        b = parse_page(second, EDICTES)
        self.assertEqual(len(a + b), 2)
        self.assertNotEqual(a[0]["id"], b[0]["id"])

    def test_active_board_notice_is_parsed(self):
        html = '<article><p><strong>Exposició pública de la sol·licitud IFLEX</strong></p><ul><li><a href="https://www.ddgi.cat/municipis/Ulla/iflex/projecte.pdf">Projecte bàsic</a></li></ul></article>'
        rows = parse_page(html, BOARD)
        self.assertEqual(rows[0]["titulo"], "Exposició pública de la sol·licitud IFLEX")
        self.assertEqual(rows[0]["adjuntos"][0]["titulo"], "Projecte bàsic")


if __name__ == "__main__":
    unittest.main()
