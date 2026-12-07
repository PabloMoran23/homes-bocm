from __future__ import annotations

import json
import unittest
from urllib.parse import parse_qs, urlparse
from urllib.request import Request

from municipio.adapters.o_vicedo import OVicedoAyuntamientoAdapter, parse_wordpress_posts
from municipio.gestiona_board import BoardResult


def post(post_id: int, title: str, url: str, published: str = "2026-01-02T10:00:00") -> dict:
    return {
        "id": post_id,
        "date": published,
        "link": url,
        "title": {"rendered": title},
        "content": {"rendered": f"<p>{title}</p>"},
        "categories": [16, 254],
        "_embedded": {"wp:term": [[{"taxonomy": "category", "name": "Avisos"}]]},
    }


class OVicedoAdapterTest(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_publication_metadata(self):
        payload = json.dumps([
            post(41, "Acta de selección de auxiliar administrativo", "https://concellodovicedo.org/acta/")
        ])
        row = parse_wordpress_posts(
            payload, "avisos", "Avisos", "https://concellodovicedo.org/categoria/actualidade/avisos/"
        )[0]
        self.assertEqual(row["id"], "o-vicedo-wp-41")
        self.assertEqual(row["titulo"], "Acta de selección de auxiliar administrativo")
        self.assertEqual(row["fecha_publicacion"], "2026-01-02")
        self.assertEqual(row["categoria"], ["Avisos"])

    def test_read_anuncios_visits_multiple_archive_pages_and_unions_all_subjects(self):
        pages = {
            (16, 1): [post(101, "Festa cultural", "https://concellodovicedo.org/festa/")],
            (16, 2): [post(102, "Regulamento municipal", "https://concellodovicedo.org/regulamento/")],
            (254, 1): [post(101, "Festa cultural", "https://concellodovicedo.org/festa/")],
            (254, 2): [post(102, "Regulamento municipal", "https://concellodovicedo.org/regulamento/")],
        }
        requested = []

        def fetch_json(request: Request):
            query = parse_qs(urlparse(request.full_url).query)
            category = int(query["categories"][0])
            page_number = int(query["page"][0])
            requested.append((category, page_number))
            body = json.dumps(pages[(category, page_number)]).encode()
            return body, {"X-WP-TotalPages": "2", "X-WP-Total": "2"}

        board_result = BoardResult(
            board_url="https://concellodovicedo.sedelectronica.es/board/",
            anuncios=[{
                "id": "gestiona-empleo-1", "fuente": "gestiona",
                "titulo": "Acta selección auxiliar administrativo", "categoria": "Emprego Público",
                "procedimiento": "Seleccións de Persoal", "fecha_publicacion": "2026-01-03",
                "url": "https://concellodovicedo.sedelectronica.es/preview-document/1",
            }],
            clicks=0,
            truncated=False,
        )
        adapter = OVicedoAyuntamientoAdapter(
            "o-vicedo",
            {"fetch_json": fetch_json, "board_reader": lambda *args, **kwargs: board_result},
        )

        result = adapter.read_anuncios("https://concellodovicedo.sedelectronica.es/board/")

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 4)
        self.assertEqual(set(requested), {(16, 1), (16, 2), (254, 1), (254, 2)})
        self.assertEqual(len(result.anuncios), 3)  # two mirrored posts plus the board's employment notice
        titles = {row["titulo"] for row in result.anuncios}
        self.assertEqual(titles, {"Acta selección auxiliar administrativo", "Festa cultural", "Regulamento municipal"})
        self.assertIn("o-vicedo-wp-101", {row["id"] for row in result.anuncios})


if __name__ == "__main__":
    unittest.main()
