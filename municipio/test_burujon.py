import unittest

from municipio.adapters.burujon import enrich_detail, parse_archive


class BurujonArchiveParserTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_category_date(self):
        html = """
        <html><body><article>
          <h2 class="entry-title"><a href="https://burujon.es/convocatoria-empleo/">Bases para selección de personal</a></h2>
          <div class="entry-meta"><time datetime="2026-03-05T12:00:00+01:00">5 de marzo de 2026</time></div>
          <div class="cat-links"><a>Ayuntamiento</a><a>Empleo</a></div>
          <div class="entry-summary">Convocatoria de empleo municipal.</div>
        </article></body></html>
        """
        rows, next_page = parse_archive(html)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bases para selección de personal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-05")
        self.assertEqual(rows[0]["categoria"], "Ayuntamiento, Empleo")
        self.assertEqual(rows[0]["descripcion"], "Convocatoria de empleo municipal.")
        self.assertTrue(rows[0]["id"].startswith("burujon-web-"))

    def test_extracts_next_page_and_does_not_filter_categories(self):
        html = """
        <article><h2 class="entry-title"><a href="https://burujon.es/bando/">Bando de festejos</a></h2>
        <time datetime="2026-06-02">2 de junio de 2026</time><div class="cat-links"><a>Ayuntamiento</a></div></article>
        <nav class="navigation"><a class="next" href="/category/ayuntamiento/page/2/">Página siguiente</a></nav>
        """
        rows, next_page = parse_archive(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bando de festejos")
        self.assertEqual(next_page, "https://burujon.es/category/ayuntamiento/page/2/")

    def test_follows_numbered_archive_pagination(self):
        html = """
        <article><h2 class="entry-title"><a href="/bando-cortes/">Bando de cortes de agua</a></h2></article>
        <nav class="pagination">
          <span class="page-numbers current">2</span>
          <a class="page-numbers" href="/category/ayuntamiento/page/3/">3</a>
          <a class="page-numbers" href="/category/ayuntamiento/page/4/">4</a>
        </nav>
        """
        rows, next_page = parse_archive(html, "https://burujon.es/category/ayuntamiento/page/2/")
        self.assertEqual(rows[0]["titulo"], "Bando de cortes de agua")
        self.assertEqual(next_page, "https://burujon.es/category/ayuntamiento/page/3/")

    def test_detail_preserves_document_links_and_procedure_text(self):
        row = {"url": "https://burujon.es/anuncio/", "descripcion": None, "adjuntos": []}
        html = """
        <article><div class="cat-links"><a>Ayuntamiento</a><a>Normativa</a></div>
        <div class="entry-content"><p>Expediente: 42/2026. Aprobación de ordenanza.</p>
        <p><a href="/wp-content/uploads/2026/06/anuncio.pdf">Descargar anuncio</a></p></div></article>
        """
        enriched = enrich_detail(row, html)
        self.assertEqual(enriched["expediente"], "42/2026")
        self.assertEqual(enriched["categoria"], "Ayuntamiento, Normativa")
        self.assertEqual(enriched["attachment_links"], ["https://burujon.es/wp-content/uploads/2026/06/anuncio.pdf"])
        self.assertIn("Aprobación de ordenanza", enriched["descripcion"])


if __name__ == "__main__":
    unittest.main()
