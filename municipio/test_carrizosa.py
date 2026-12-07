import unittest

from municipio.adapters.carrizosa import read_archive


class CarrizosaArchiveTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        page = '''<div class="entry-content"><ul><li><a href="https://carrizosa.es/wp-content/uploads/2025/03/acta.pdf">Acta comisión de selección</a></li></ul></div>'''
        rows, linked = __import__("municipio.adapters.carrizosa", fromlist=["archive_records"]).archive_records(page, "https://carrizosa.es/etablon/")
        self.assertEqual(linked, [])
        self.assertEqual(rows[0]["titulo"], "Acta comisión de selección")
        self.assertEqual(rows[0]["fecha_publicacion"], None)

    def test_follows_pagination_and_unions_all_pages(self):
        pages = {
            "https://carrizosa.es/etablon/": '''<div class="entry-content"><a href="/wp-content/uploads/a.pdf">Aviso general</a></div><a class="next" href="?page=2">Siguiente</a>''',
            "https://carrizosa.es/etablon/?page=2": '''<div class="entry-content"><a href="/wp-content/uploads/b.pdf">Ordenanza</a></div>''',
        }
        result = read_archive(fetch=pages.__getitem__)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso general", "Ordenanza"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
