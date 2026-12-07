import unittest

from municipio.adapters.guadamur import ARCHIVE_URL, parse_archive_page, read_archive


def archive_page(title, attachment, *, next_href=None):
    next_link = f'<nav class="navigation pagination"><a class="next" href="{next_href}">Siguiente</a></nav>' if next_href else ""
    return f'''<html><article><div class="elementor-accordion-item">
      <div class="elementor-tab-title"><a>ANUNCIOS GENERALES</a></div>
      <div class="elementor-tab-content"><a href="{attachment}">{title}</a></div>
    </div></article>{next_link}</html>'''


class Response:
    def __init__(self, url, text):
        self.url = url
        self.text = text

    def raise_for_status(self):
        pass


class GuadamurArchiveTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = archive_page("LISTA DE PERSONAS ADMITIDAS", "/wp-content/uploads/lista.pdf")
        rows, next_url = parse_archive_page(ARCHIVE_URL, html)
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "LISTA DE PERSONAS ADMITIDAS")
        self.assertEqual(rows[0]["categoria"], "ANUNCIOS GENERALES")
        self.assertEqual(rows[0]["url"], "https://www.guadamur.es/wp-content/uploads/lista.pdf")
        self.assertIsNone(rows[0]["fecha_publicacion"])

    def test_all_archive_pages_are_visited_and_union_is_returned(self):
        pages = {
            ARCHIVE_URL: archive_page("BANDO", "/wp-content/uploads/bando.pdf", next_href="?paged=2"),
            "https://www.guadamur.es/anuncios/?paged=2": archive_page(
                "AVISO", "/wp-content/uploads/aviso.pdf"
            ),
        }
        visited = []

        def fetch(url, **kwargs):
            visited.append(url)
            return Response(url, pages[url])

        rows, count, truncated = read_archive(fetch=fetch)
        self.assertEqual(count, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual(visited, list(pages))


if __name__ == "__main__":
    unittest.main()
