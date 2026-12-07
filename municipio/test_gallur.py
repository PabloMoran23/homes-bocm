import unittest

from municipio.adapters.gallur import parse_archive_page


class GallurArchiveTests(unittest.TestCase):
    def test_captures_non_urban_notice_and_published_date(self):
        html = '''<article class="post-42 post category-tablon-municipal">
          <h2 class="entry-title"><a href="https://gallur.es/aviso-padron/">Aprobación y exposición del padrón</a></h2>
          <time datetime="2026-03-04T10:00:00+01:00">4 de marzo de 2026</time>
          <div class="entry-summary">Exposición del padrón municipal.</div>
        </article>'''
        rows, next_page = parse_archive_page(html, "https://gallur.es/categoria/tablon-municipal/")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aprobación y exposición del padrón")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertEqual(rows[0]["categoria"], "Tablón Municipal")
        self.assertEqual(rows[0]["url"], "https://gallur.es/aviso-padron/")

    def test_follows_archive_pagination_link(self):
        html = '''<article class="post-43 post category-tablon-municipal">
          <h2 class="entry-title"><a href="/bando/">Bando municipal</a></h2></article>
          <a class="next page-numbers" href="/categoria/tablon-municipal/page/2/">Siguiente</a>'''
        rows, next_page = parse_archive_page(html, "https://gallur.es/categoria/tablon-municipal/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(next_page, "https://gallur.es/categoria/tablon-municipal/page/2/")


if __name__ == "__main__":
    unittest.main()
