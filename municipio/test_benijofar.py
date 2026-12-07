import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from municipio.adapters.benijofar import (
    ARCHIVE_URL,
    BenijofarAyuntamientoAdapter,
    _category_url,
    parse_wordpress_posts,
    read_wordpress_archive,
)
from municipio.gestiona_board import BoardResult


class BenijofarAdapterTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_source_metadata(self):
        rows = parse_wordpress_posts([{
            "id": 891,
            "date": "2026-12-02T10:15:00",
            "link": "https://www.benijofar.es/bases-cheque-bebe/",
            "title": {"rendered": "Bases cheque bebé"},
            "excerpt": {"rendered": "Ayudas municipales para familias."},
            "content": {"rendered": '<p>Solicitudes</p><a href="/wp-content/uploads/2026/bases.pdf">Bases</a>'},
            "categories": [58, 56],
        }], {58: "Empleo", 56: "Tablón"})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Tablón")
        self.assertEqual(rows[0]["categorias"], ["Empleo", "Tablón"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["descripcion"], "Ayudas municipales para familias.")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.benijofar.es/wp-content/uploads/2026/bases.pdf")

    def test_reads_all_archive_pages_and_stops_at_reported_last_page(self):
        calls = []
        pages = {
            1: ([{"id": 1, "date": "2025-01-02T12:00:00", "link": "https://www.benijofar.es/post-1/", "title": {"rendered": "Aviso uno"}}], {"X-WP-TotalPages": "2"}),
            2: ([{"id": 2, "date": "2025-01-03T12:00:00", "link": "https://www.benijofar.es/post-2/", "title": {"rendered": "Bases empleo"}}], {"X-WP-TotalPages": "2"}),
        }
        def get_json(url):
            calls.append(url)
            if url == _category_url():
                return ([{"id": 56, "slug": "tablon", "link": ARCHIVE_URL, "count": 2}], {})
            page = int(parse_qs(urlparse(url).query)["page"][0])
            return pages[page]

        result = read_wordpress_archive(get_json=get_json)
        self.assertEqual(len(calls), 3)
        self.assertEqual(calls[0], _category_url())
        self.assertEqual(result.board_url, ARCHIVE_URL)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)

    def test_unions_sources_and_propagates_truncation(self):
        adapter = BenijofarAyuntamientoAdapter("benijofar")
        gestion = BoardResult("https://benijofar.sedelectronica.es/board/", [{"id": "g1", "url": "https://docs.example/g1", "titulo": "OEP"}], 2, True)
        archive = BoardResult(ARCHIVE_URL, [{"id": "w1", "url": "https://www.benijofar.es/ayudas/", "titulo": "Ayudas"}], 1, False)
        with patch("municipio.adapters.benijofar.read_board", return_value=gestion), patch("municipio.adapters.benijofar.read_wordpress_archive", return_value=archive):
            result = adapter.read_anuncios(gestion.board_url)
        self.assertEqual({row["id"] for row in result.anuncios}, {"g1", "w1"})
        self.assertEqual(result.clicks, 3)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
