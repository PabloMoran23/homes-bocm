import unittest
from unittest.mock import patch

from municipio.adapters.costitx import (
    ARCHIVE_URL,
    CostitxAyuntamientoAdapter,
    parse_archive_detail,
    parse_archive_page,
)
from municipio.gestiona_board import BoardResult


class CostitxParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_date_and_attachment(self):
        detail = '''
        <article class="advertisement-detail"><h1>Tarifa reduïda</h1>
        <div>Data de publicació 29/01/2020</div><div>Documents adjunts
        <a href="/sites/cilma_costitx/files/2020-01/tarifa.pdf">Tarifa reduïda</a></div>
        </article>'''
        record = parse_archive_detail(detail, "https://ajcostitx.net/ca/anuncis/tarifa-reduida")
        self.assertEqual(record["titulo"], "Tarifa reduïda")
        self.assertEqual(record["fecha_publicacion"], "2020-01-29")
        self.assertEqual(record["adjuntos"][0]["url"], "https://ajcostitx.net/sites/cilma_costitx/files/2020-01/tarifa.pdf")

    def test_archive_pagination_is_followed_and_union_deduplicated(self):
        page1 = '''<a href="/ca/anuncis/aviso-a">Avís A</a>
        <ul class="pager"><li class="pager__item pager__item--next">
        <a rel="next" href="?page=1">Next</a></li></ul>'''
        page2_url = "https://ajcostitx.net/ca/anuncis?page=1"
        page2 = '''<a href="/ca/anuncis/aviso-a">Avís A</a>
        <a href="/ca/anuncis/aviso-b">Avís B</a>'''
        detail = lambda title: f'<article class="advertisement-detail"><h1>{title}</h1><p>Data de publicació 02/04/2022</p></article>'
        pages = {
            ARCHIVE_URL: page1,
            page2_url: page2,
            "https://ajcostitx.net/ca/anuncis/aviso-a": detail("Avís A"),
            "https://ajcostitx.net/ca/anuncis/aviso-b": detail("Avís B"),
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        adapter = CostitxAyuntamientoAdapter("costitx", {"fetch": fetch})
        with patch("municipio.adapters.costitx.read_board", return_value=BoardResult(
            board_url="https://costitx.sedelectronica.es/board/", anuncios=[], clicks=0, truncated=False
        )):
            result = adapter.read_anuncios("https://costitx.sedelectronica.es/board/")
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Avís A", "Avís B"})
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn(page2_url, visited)

    def test_archive_parser_finds_next_page(self):
        rows, pages = parse_archive_page('<a href="/ca/anuncis/x">X</a><a rel="next" href="?page=1">Següent</a>')
        self.assertEqual(rows[0]["titulo"], "X")
        self.assertEqual(pages, ["https://ajcostitx.net/ca/anuncis?page=1"])


if __name__ == "__main__":
    unittest.main()
