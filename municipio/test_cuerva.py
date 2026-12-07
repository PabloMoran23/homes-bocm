import unittest
from unittest.mock import patch

from municipio.adapters.cuerva import (
    API_URL,
    CATEGORY_URL,
    BOARD_URL,
    ARCHIVE_URL,
    CuervaAyuntamientoAdapter,
    parse_wordpress_posts,
)
from municipio.gestiona_board import BoardResult


class _Response:
    def __init__(self, total_pages):
        self.headers = {"X-WP-TotalPages": str(total_pages)}


def _post(post_id, title, category_id, date, content=""):
    return {
        "id": post_id,
        "date": date + "T12:00:00",
        "date_gmt": date + "T11:00:00",
        "link": f"https://cuerva.es/aviso-{post_id}/",
        "title": {"rendered": title},
        "content": {"rendered": content},
        "categories": category_id if isinstance(category_id, list) else [category_id],
    }


class CuervaNoticeTests(unittest.TestCase):
    def test_parse_keeps_non_urbanism_notice_and_original_category(self):
        rows = parse_wordpress_posts(
            [_post(22, "Convocatoria de empleo temporal", 5, "2025-02-04",
                  '<p>Proceso selectivo municipal.</p><a href="/wp-content/uploads/bases.pdf">Bases</a>')],
            {5: "Empleo"},
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-02-04")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://cuerva.es/wp-content/uploads/bases.pdf")

    def test_archive_walks_every_page_and_returns_union_with_gestina(self):
        calls = []
        archive_html = (
            '<article><h2><a href="https://cuerva.es/aviso-1/">Bando</a></h2></article>'
            '<article><h2><a href="https://cuerva.es/aviso-2/">Empleo</a></h2></article>'
        )

        def fake_fetch(url, params):
            calls.append((url, dict(params or {})))
            if url == CATEGORY_URL:
                return ([{"id": 12, "name": "Tablón de Anuncios"}, {"id": 5, "name": "Empleo"}], _Response(1))
            self.assertNotIn("categories", params)
            if params["page"] == 1:
                return ([_post(1, "Bando de cortes de agua", [12, 15], "2024-01-03")], _Response(2))
            return ([_post(2, "Bases de empleo temporal", [12, 5], "2024-01-04")], _Response(2))

        def fake_archive(url):
            self.assertEqual(url, ARCHIVE_URL)
            return archive_html

        archive, extra_pages, truncated = CuervaAyuntamientoAdapter._read_archive(fake_fetch, fake_archive)
        self.assertEqual(len(archive), 2)
        self.assertEqual(extra_pages, 1)
        self.assertFalse(truncated)
        self.assertEqual([x[1]["page"] for x in calls if x[0] == API_URL], [1, 2])
        self.assertIn("Empleo", archive[1]["categoria"])

        board_row = {"id": "gestiona-cuerva-1", "titulo": "Aviso vigente", "url": "https://cuerva.sedelectronica.es/preview-document/example"}
        board = BoardResult(BOARD_URL, [board_row], clicks=2, truncated=False)
        adapter = CuervaAyuntamientoAdapter("cuerva", {"fetch_json": fake_fetch, "fetch_archive": fake_archive})
        with patch("municipio.adapters.cuerva.read_board", return_value=board):
            combined = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(len(combined.anuncios), 3)
        self.assertEqual(combined.clicks, 3)
        self.assertFalse(combined.truncated)
        self.assertTrue(any(row["id"] == board_row["id"] for row in combined.anuncios))


if __name__ == "__main__":
    unittest.main()
