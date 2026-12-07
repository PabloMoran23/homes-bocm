import unittest

from municipio.adapters.iurreta import ALL, LEGACY, read_iurreta_board, parse_board_page, parse_legacy_page


def _card(slug, title, category="Otros"):
    return f'''<div class="princiNews">
      <a href="/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/{slug}.aspx">{title}</a>
      <span>Remitente: Ayuntamiento de Iurreta</span>
      <span>Categoría: {category}</span>
      <span>Tiempo de vigencia: 03/04/2026 - 20/04/2026</span>
      <span>Edicto o anuncio:</span>
      <a href="/TablonDocumentos/{slug}.pdf">Documento oficial</a>
    </div>'''


class IurretaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_category_and_attachment(self):
        markup = '<html>www.iurreta.eus tablonanuncios ' + _card(
            "20260403-anuncio-01", "Oferta de empleo", "Otros"
        ) + "</html>"
        rows, _ = parse_board_page(markup, ALL)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["categoria"], "Otros")
        self.assertEqual(row["fecha_inicio_vigencia"], "2026-04-03")
        self.assertEqual(row["fecha_fin_vigencia"], "2026-04-20")
        self.assertEqual(row["adjuntos"][0]["url"], "https://www.iurreta.eus/TablonDocumentos/20260403-anuncio-01.pdf")
        self.assertTrue(row["url"].startswith("https://www.iurreta.eus/"))

    def test_reads_pagination_and_deduplicates(self):
        second = ALL + "?page=2"
        pages = {
            ALL: ('<html>www.iurreta.eus tablonanuncios '
                  + _card("20260403-anuncio-01", "Oferta de empleo")
                  + '<a href="?page=2">2</a></html>'),
            second: ('<html>www.iurreta.eus tablonanuncios '
                     + _card("20260404-anuncio-02", "Aprobación de presupuesto", "Otros")
                     + '</html>'),
        }

        def fetch(url):
            if url in pages:
                return pages[url]
            return '<html>www.iurreta.eus tablonanuncios</html>'

        result = read_iurreta_board(ALL, fetch=fetch)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios},
                         {"Oferta de empleo", "Aprobación de presupuesto"})
        self.assertGreaterEqual(result.clicks, 3)  # all list, landing, archive, page 2

    def test_static_public_archive_is_captured_without_invented_dates(self):
        markup = '''<html><body><main id="ArticleContent">
          <a href="/es-ES/Ayuntamiento/tablondeanuncios/Documents/20241024-bases.pdf">
            Bases convocatoria 2024
          </a>
        </main></body></html>'''
        rows = parse_legacy_page(markup, LEGACY)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], None)
        self.assertIsNone(rows[0]["fecha_inicio_vigencia"])
        self.assertEqual(rows[0]["adjuntos"][0]["url"],
                         "https://www.iurreta.eus/es-ES/Ayuntamiento/tablondeanuncios/Documents/20241024-bases.pdf")

    def test_looping_pagination_is_bounded_and_reported(self):
        looping = ALL + "?page=2"
        markup = ('<html>www.iurreta.eus tablonanuncios '
                  + _card("20260403-anuncio-01", "Oferta de empleo")
                  + '<a href="?page=2">2</a></html>')

        def fetch(_url):
            return markup

        result = read_iurreta_board(ALL, fetch=fetch, max_pages=3)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
