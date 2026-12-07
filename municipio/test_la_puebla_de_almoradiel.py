import unittest

from municipio.adapters.la_puebla_de_almoradiel import (
    parse_archive_page,
    parse_post_page,
)


class MunicipalArchiveParserTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_explicit_date(self):
        document = '''
        <html><article class="post">
          <h2><a href="https://lapuebladealmoradiel.es/bolsa-monitores/">Bolsa de monitores escuela de pádel</a></h2>
          <div class="herald-date"><span class="updated">26 febrero, 2026</span></div>
          <div class="entry-content">Bases y plazo de solicitudes.</div>
          <div class="entry-category"><a href="/categoria/bandos/">Bandos</a></div>
        </article></html>'''
        rows, next_page = parse_archive_page(document, "https://lapuebladealmoradiel.es/categoria/bandos/")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bolsa de monitores escuela de pádel")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-26")
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertTrue(rows[0]["id"].startswith("lapuebla-web-"))

    def test_follows_archive_pagination(self):
        document = '''
        <article><h2><a href="/aviso/">Aviso municipal</a></h2></article>
        <nav class="herald-pagination"><a class="next page-numbers" href="/categoria/bandos/page/2/">Siguiente</a></nav>'''
        rows, next_page = parse_archive_page(document, "https://lapuebladealmoradiel.es/categoria/bandos/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(next_page, "https://lapuebladealmoradiel.es/categoria/bandos/page/2/")

    def test_detail_keeps_published_attachment_links(self):
        document = '''<article><time datetime="2025-11-05">5 noviembre</time>
        <div class="entry-content"><p>Convocatoria municipal.</p>
        <a href="/wp-content/uploads/bases.pdf">Bases</a></div></article>'''
        detail = parse_post_page(document, "https://lapuebladealmoradiel.es/aviso/")
        self.assertEqual(detail["fecha_publicacion"], "2025-11-05")
        self.assertIn("Convocatoria municipal.", detail["descripcion"])
        self.assertEqual(detail["adjuntos"], ["https://lapuebladealmoradiel.es/wp-content/uploads/bases.pdf"])


if __name__ == "__main__":
    unittest.main()
