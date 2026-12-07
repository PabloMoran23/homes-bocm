import unittest

from municipio.adapters.la_garrovilla import ARCHIVE_URL, parse_archive_page


class LaGarrovillaArchiveTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_original_category(self):
        page = '''
        <article class="post-123 post type-post category-anuncios category-empleo">
          <h2><a class="post__title-link" href="https://ayto-lagarrovilla.es/bases-plaza/">Bases de una plaza de auxiliar</a></h2>
          <div class="post__content"><p>Convocatoria de empleo público municipal.</p>
            <div><a href="http://ayto-lagarrovilla.es/wp-content/uploads/bases.pdf">Bases</a></div>
          </div>
          <span class="post__meta-date">4 abril, 2025</span>
          <a class="post__term-link" href="/category/anuncios/">Anuncios</a>
          <a class="post__term-link" href="/category/empleo/">Empleo</a>
        </article>
        '''
        rows, next_url = parse_archive_page(page, ARCHIVE_URL)
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["id"], "lagarrovilla-wp-123")
        self.assertEqual(row["titulo"], "Bases de una plaza de auxiliar")
        self.assertEqual(row["fecha_publicacion"], "2025-04-04")
        self.assertEqual(row["categoria"], "Anuncios, Empleo")
        self.assertIn("Convocatoria de empleo público", row["descripcion"])
        self.assertEqual(row["adjuntos"], ["https://ayto-lagarrovilla.es/wp-content/uploads/bases.pdf"])

    def test_extracts_next_page_and_multiple_notice_cards(self):
        first = '''
        <article class="post-10"><a class="post__title-link" href="/aviso-a/">Aviso A</a></article>
        <article class="post-11"><a class="post__title-link" href="/aviso-b/">Aprobación de ordenanza</a></article>
        <a class="next page-numbers" href="https://ayto-lagarrovilla.es/category/anuncios/page/2/" rel="next">Siguiente</a>
        '''
        rows, next_url = parse_archive_page(first, ARCHIVE_URL)
        self.assertEqual([row["documento_id"] for row in rows], ["10", "11"])
        self.assertEqual(next_url, "https://ayto-lagarrovilla.es/category/anuncios/page/2/")

        second = '''<article class="post-12"><a class="post__title-link" href="/aviso-c/">Anuncio de información pública</a></article>'''
        rows2, next_url2 = parse_archive_page(second, next_url)
        self.assertEqual(len(rows2), 1)
        self.assertIsNone(next_url2)


if __name__ == "__main__":
    unittest.main()
