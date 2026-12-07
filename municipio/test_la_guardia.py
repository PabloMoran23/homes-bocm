"""Deterministic tests for La Guardia's municipal notice readers."""
import json
import unittest
from unittest.mock import patch

import requests

from municipio.adapters.la_guardia import LaGuardiaAyuntamientoAdapter, parse_municipal_post
from municipio.gestiona_board import BoardResult, parse_rows


BOARD_URL = "https://ayuntamientolaguardia.sedelectronica.es/board/"


def post(post_id, title, date, category):
    return {
        "id": post_id,
        "link": f"https://laguardiatoledo.es/notice-{post_id}/",
        "date": f"{date}T10:00:00",
        "title": {"rendered": title},
        "excerpt": {"rendered": "<p>Texto publicado</p>"},
        "content": {"rendered": '<p>Detalle <a href="https://laguardiatoledo.es/wp-content/uploads/notice.pdf">Descarga</a></p>'},
        "_embedded": {"wp:term": [[{"taxonomy": "category", "name": category}]]},
    }


class LaGuardiaNoticeTests(unittest.TestCase):
    def test_keeps_non_urbanism_post_category_date_and_attachment(self):
        row = parse_municipal_post(post(42, "AVISO CONSULTORIO MÉDICO", "2026-11-12", "Empleo y Desarrollo"))

        self.assertEqual(row["titulo"], "AVISO CONSULTORIO MÉDICO")
        self.assertEqual(row["categoria"], "Empleo y Desarrollo")
        self.assertEqual(row["fecha_publicacion"], "2026-11-12")
        self.assertEqual(row["adjuntos"][0]["url"], "https://laguardiatoledo.es/wp-content/uploads/notice.pdf")
        self.assertTrue(row["id"].startswith("laguardia-web-"))

    def test_combines_all_pages_with_the_gestiona_board(self):
        page1, page2 = requests.Response(), requests.Response()
        for response, number, posts in (
            (page1, 1, [post(1, "AVISO MÉDICO", "2026-11-12", "Información Municipal")]),
            (page2, 2, [post(2, "BASES CONCURSO", "2026-11-13", "Anuncios")]),
        ):
            response.status_code = 200
            response.url = f"https://laguardiatoledo.es/wp-json/wp/v2/posts?page={number}"
            response.headers["X-WP-TotalPages"] = "2"
            response._content = json.dumps(posts).encode("utf-8")

        board_row = {
            "id": "gestiona-example", "fuente": "gestiona", "titulo": "Bando local",
            "url": "https://ayuntamientolaguardia.sedelectronica.es/preview-document/example",
        }
        adapter = LaGuardiaAyuntamientoAdapter("la-guardia")
        with patch("municipio.adapters.la_guardia.requests.get", side_effect=[page1, page2]) as get, patch(
            "municipio.adapters.la_guardia.read_board",
            return_value=BoardResult(BOARD_URL, [board_row], 0, False),
        ):
            result = adapter.read_anuncios(BOARD_URL)

        self.assertEqual(len(result.anuncios), 3)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(get.call_count, 2)
        self.assertEqual({row["id"] for row in result.anuncios}, {
            "gestiona-example",
            parse_municipal_post(post(1, "AVISO MÉDICO", "2026-11-12", "Información Municipal"))["id"],
            parse_municipal_post(post(2, "BASES CONCURSO", "2026-11-13", "Anuncios"))["id"],
        })

    def test_gestional_parser_keeps_non_urbanism_notice_metadata(self):
        page = '''<table><tr>
          <td class="class_name"><a href="https://ayuntamientolaguardia.sedelectronica.es/preview-document/0292b6d9-80e3-4ff6-a9f1-88bb3c7c6c3d">BASES DEL IV CONCURSO DE BELENES</a></td>
          <td class="class_folderCode">839/2026</td><td class="class_folderName">Fiestas</td>
          <td class="class_boardCategory">Anuncios</td><td class="class_description">Bases reguladoras</td>
          <td class="class_dateFrom">23/11/2026</td></tr></table>'''
        rows = parse_rows(page, BOARD_URL)
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["procedimiento"], "Fiestas")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-23")


if __name__ == "__main__":
    unittest.main()
