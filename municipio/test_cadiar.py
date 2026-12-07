import unittest

from municipio.adapters.cadiar import ARCHIVE_URL, crawl_archive, parse_archive_page


def archive_page(cards: str, next_link: str = "") -> str:
    return f"""<!doctype html><html><body>
      <h1 class="titulo">Tablón de anuncios y edictos</h1>
      <article>{cards}</article>{next_link}
    </body></html>"""


class CadiarArchiveTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_explicit_metadata(self):
        page = archive_page(
            '<div class="ficha_pdf"><h4><a href="https://cadiar.es/wp-content/uploads/2026/12/lista.pdf">'
            'Lista provisional de admitidos auxiliar administrativo</a></h4>'
            '<h5 class="fecha_doc">04/12/2026</h5><div class="descripcion_doc"><p>Empleo público</p></div></div>'
        )
        rows, next_url = parse_archive_page(page, ARCHIVE_URL)
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertIn("auxiliar administrativo", rows[0]["titulo"])
        self.assertEqual(rows[0]["url_documento"], "https://cadiar.es/wp-content/uploads/2026/12/lista.pdf")

    def test_crawls_and_deduplicates_all_explicitly_paginated_pages(self):
        second_url = ARCHIVE_URL + "?page=2"
        first = archive_page(
            '<div class="ficha_pdf"><h4><a href="/wp-content/uploads/a.pdf">Aviso municipal</a></h4>'
            '<h5 class="fecha_doc">01/01/2026</h5></div>',
            f'<a rel="next" href="{second_url}">Siguiente</a>',
        )
        second = archive_page(
            '<div class="ficha_pdf"><h4><a href="/wp-content/uploads/a.pdf">Aviso municipal</a></h4></div>'
            '<div class="ficha_pdf"><h4><a href="/wp-content/uploads/b.pdf">Bando de fiestas</a></h4></div>',
        )
        visited = []

        def fetch(url):
            visited.append(url)
            return first if url == ARCHIVE_URL else second

        rows, pages, truncated = crawl_archive(ARCHIVE_URL, fetch=fetch)
        self.assertEqual(visited, [ARCHIVE_URL, second_url])
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual({row["url_documento"] for row in rows}, {
            "https://cadiar.es/wp-content/uploads/a.pdf",
            "https://cadiar.es/wp-content/uploads/b.pdf",
        })


if __name__ == "__main__":
    unittest.main()
