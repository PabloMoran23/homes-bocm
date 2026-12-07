import json
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from municipio.adapters.monterrubio_de_armuna import (
    MonterrubioDeArmunaAdapter,
    parse_wordpress_posts,
    read_wordpress_posts,
)


def post(post_id, title, category, date, content=""):
    return {
        "id": post_id,
        "date": date,
        "link": f"https://monterrubiodearmuna.es/publicacion-{post_id}/",
        "title": {"rendered": title},
        "content": {"rendered": content},
        "_embedded": {"wp:term": [[{"taxonomy": "category", "name": category}]]},
    }


class MonterrubioAdapterTests(unittest.TestCase):
    def test_non_urbanism_employment_notice_and_original_category(self):
        rows = [post(
            91,
            "Anuncio contratación auxiliar administrativo",
            "Anuncio secretaria",
            "2026-08-25T10:00:00",
            '<p>Convocatoria de empleo.</p><a href="/wp-content/uploads/convocatoria.pdf">PDF</a>',
        )]
        parsed = parse_wordpress_posts(rows)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["id"], "monterrubio-wp-post-91")
        self.assertEqual(parsed[0]["categoria"], "Anuncio secretaria")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-08-25")
        self.assertIn("https://monterrubiodearmuna.es/wp-content/uploads/convocatoria.pdf", parsed[0]["adjuntos"])

    def test_wordpress_archive_pagination_and_deduplication(self):
        payloads = {
            1: [post(1, "Aviso municipal", "Aviso", "2026-01-02T09:00:00")],
            2: [post(2, "Anuncio de empleo", "Anuncio secretaria", "2026-01-03T09:00:00")],
        }
        calls = []

        def fetch(url):
            page = int(parse_qs(urlparse(url).query)["page"][0])
            calls.append(page)
            headers = {"x-wp-totalpages": "2"}
            return json.dumps(payloads[page]).encode(), headers

        rows, pages, truncated = read_wordpress_posts(fetch=fetch)
        self.assertEqual(calls, [1, 2])
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual({row["id"] for row in rows}, {"monterrubio-wp-post-1", "monterrubio-wp-post-2"})

    def test_shared_board_and_municipal_archive_return_union(self):
        board_result = type("Result", (), {"anuncios": [{"id": "gestiona-1"}], "clicks": 0, "truncated": False})()
        posts = [{"id": "monterrubio-wp-post-1"}]
        with patch("municipio.adapters.monterrubio_de_armuna.read_board", return_value=board_result), \
             patch("municipio.adapters.monterrubio_de_armuna.read_wordpress_posts", return_value=(posts, 1, False)), \
             patch("municipio.adapters.monterrubio_de_armuna.read_public_archive", return_value=([], False)), \
             patch("municipio.adapters.monterrubio_de_armuna._check_diputacion_empty", return_value=True):
            result = MonterrubioDeArmunaAdapter("monterrubio-de-armuna").read_anuncios(
                "https://monterrubiodearmuna.sedelectronica.es/board/"
            )
        self.assertEqual({row["id"] for row in result.anuncios}, {"gestiona-1", "monterrubio-wp-post-1"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
