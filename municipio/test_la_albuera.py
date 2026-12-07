import unittest
from unittest.mock import Mock

from municipio.adapters.la_albuera import (
    LaAlbueraAyuntamientoAdapter,
    parse_publications,
    parse_wp_detail,
    parse_wp_page,
)


class LaAlbueraParserTests(unittest.TestCase):
    def test_publications_keep_non_employment_notice_and_explicit_date(self):
        html = '''<table id="tabla-publicaciones"><tbody><tr id="row-12">
          <span id="archivo_actual_12">ORDENANZA.pdf</span>
          <td id="fecha_12">03/18/2026</td><td id="nombre_12">Ordenanza fiscal municipal</td>
          <td><a href="./archivos/publicaciones/ORDENANZA.pdf">Documento</a></td>
        </tr></tbody></table>'''
        rows = parse_publications(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Ordenanza fiscal municipal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-18")
        self.assertEqual(rows[0]["categoria"], None)
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://prodirectseguridad.com/transparencia_albuera/archivos/publicaciones/ORDENANZA.pdf")

    def test_wordpress_archive_paginates_and_captures_post_details(self):
        first_url = "https://laalbuera.com/category/anuncios/"
        second_url = "https://laalbuera.com/category/anuncios/page/2/"
        pages = {
            first_url: '<article class="post-101 category-anuncios"><h2><a href="/aviso-a/">Aviso A</a></h2><span class="updated">2026-02-01T10:00:00</span></article><a class="next page-numbers" href="/category/anuncios/page/2/">Older</a>',
            second_url: '<article class="post-102 category-anuncios"><h2><a href="/aviso-b/">Aviso B</a></h2><span class="updated">2026-01-03T10:00:00</span></article>',
            "https://laalbuera.com/aviso-a/": '<span class="entry-title">Aviso A</span><div class="post-content"><p>Texto completo</p><a href="https://files.example.org/bando.pdf">Bando</a></div><span class="updated">2026-02-01T10:00:00</span>',
            "https://laalbuera.com/aviso-b/": '<span class="entry-title">Aviso B</span><div class="post-content"><p>Texto completo B</p></div><span class="updated">2026-01-03T10:00:00</span>',
        }

        class Response:
            def __init__(self, url, text):
                self.url, self.text, self.content = url, text, text.encode()
            def raise_for_status(self):
                return None

        def fetch(url, *, data=None, headers=None):
            return Response(url, pages[url])

        adapter = LaAlbueraAyuntamientoAdapter("la-albuera", {"fetch": fetch})
        rows, page_count, detail_count, truncated = adapter._read_wp()
        self.assertEqual(page_count, 2)
        self.assertEqual(detail_count, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["titulo"] for row in rows], ["Aviso A", "Aviso B"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-01")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://files.example.org/bando.pdf")

    def test_missing_announcement_markup_fails_closed(self):
        with self.assertRaises(ValueError):
            parse_wp_page("<html><body>No hay artículo</body></html>")


if __name__ == "__main__":
    unittest.main()
