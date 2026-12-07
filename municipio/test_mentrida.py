import unittest
import re
from unittest.mock import Mock

from municipio.adapters.mentrida import (
    BOARD_URL, MentridaAyuntamientoAdapter, _municipal_records, parse_list_page,
)


def listing(titles):
    links = []
    for i, title in enumerate(titles, 1):
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        links.append(f'<div><a href="/ayuntamiento/tabl%C3%B3n-de-anuncios-y-bandos/{i}-{slug}">{title}</a></div>')
    return "<html><body>" + "".join(links) + "</body></html>"


class MentridaParserTests(unittest.TestCase):
    def test_parse_non_urbanism_notice(self):
        rows = parse_list_page(listing(["BANDO Plan de Empleo 2026 de 22 personas"]), BOARD_URL)
        self.assertEqual(len(rows), 1)
        self.assertIn("Plan de Empleo", rows[0]["title"])
        self.assertIn("mentrida.es/ayuntamiento/tabl", rows[0]["url"])

    def test_walks_multiple_archive_pages(self):
        pages = {
            BOARD_URL: listing(["BANDO Plan de Empleo 2026", "Bando transporte escolar"]),
            "https://www.mentrida.es/ayuntamiento/tabl%C3%B3n-de-anuncios-y-bandos?start=10": listing(["Anuncio de licitación municipal"]),
            "https://www.mentrida.es/ayuntamiento/tabl%C3%B3n-de-anuncios-y-bandos?start=20": "<html><body></body></html>",
        }
        calls = []

        def fetch(url):
            calls.append(url)
            response = Mock(text=pages.get(url, '<html><h1>Notice</h1><p>Published</p></html>'))
            response.raise_for_status.return_value = None
            return response

        rows, visited, truncated = _municipal_records(BOARD_URL, fetch=fetch, sleep=lambda _: None, max_pages=10)
        self.assertEqual(visited, 3)
        self.assertEqual(len(rows), 3)
        self.assertFalse(truncated)
        self.assertIn("?start=10", calls[1])


if __name__ == "__main__":
    unittest.main()
