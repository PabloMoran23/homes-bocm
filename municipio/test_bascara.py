import unittest
from unittest.mock import patch

from municipio.adapters.bascara import (
    BascaraAyuntamientoAdapter, EDICTES_URL, parse_notice_page,
)


class BascaraAdapterTests(unittest.TestCase):
    def test_notice_parser_keeps_non_urbanism_and_bop_metadata(self):
        html = '''<article><div class="entry-content"><p>Edictes</p>
        <p><a href="https://ssl4.ddgi.cat/bopV1/pdf/2026/215-0/202621509455.pdf">Convocatòria plaça administrativa</a></p>
        <p>Exercici: 2026 Bop: 215-0 Edicte: 9455</p></div></article>'''
        records, next_page = parse_notice_page(html, EDICTES_URL)
        self.assertIsNone(next_page)
        self.assertEqual(len(records), 1)
        self.assertIn("Convocatòria", records[0]["titulo"])
        self.assertEqual(records[0]["bop_edicte"], "9455")
        self.assertIsNone(records[0]["fecha_publicacion"])

    def test_reader_follows_pages_and_deduplicates(self):
        page1 = '''<article><div class="entry-content">
        <a href="https://ssl4.ddgi.cat/bopV1/pdf/2026/1-0/1.pdf">Notice one</a>
        <a rel="next" href="?page=2">Next</a></div></article>'''
        page2 = '''<article><div class="entry-content">
        <a href="https://ssl4.ddgi.cat/bopV1/pdf/2026/1-0/1.pdf">Notice one</a>
        <a href="https://ssl4.ddgi.cat/bopV1/pdf/2026/2-0/2.pdf">Notice two</a>
        </div></article>'''
        with patch("municipio.adapters.bascara._session_get", side_effect=[page1, page2]):
            result = BascaraAyuntamientoAdapter("bascara").read_anuncios(EDICTES_URL)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)


if __name__ == "__main__":
    unittest.main()
