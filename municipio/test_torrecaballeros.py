"""Deterministic tests for Torrecaballeros municipal notice sources."""
from __future__ import annotations

import unittest
import urllib.request
from unittest.mock import patch

from municipio.adapters.torrecaballeros import parse_archive_page, read_municipal_archive
from municipio.gestiona_board import parse_rows, read_board

BOARD = "https://torrecaballeros.sedelectronica.es/board/"


def row(document_id: str, title: str, category: str = "") -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción</td>
    <td class="class_dateFrom">02/12/2026</td>
    <td><a href="/board/preview-document/{document_id}">Documento</a></td></tr>'''


class TorrecaballerosBoardTests(unittest.TestCase):
    def test_parse_non_urbanism_notice_preserves_metadata(self):
        html = row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo público", "Empleo")
        record = parse_rows(html, BOARD)[0]
        self.assertEqual(record["titulo"], "Convocatoria de empleo público")
        self.assertEqual(record["categoria"], "Empleo")
        self.assertEqual(record["fecha_publicacion"], "2026-12-02")
        self.assertEqual(record["expediente"], "EXP-1")
        self.assertTrue(record["id"].startswith("gestiona-"))

    def test_gestiona_reader_follows_next_page(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table><tbody>' + row(first_id, "Bando sobre agua", "Bandos") + '</tbody></table>'
            '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = '<table><tbody>' + row(second_id, "Convocatoria de empleo", "Empleo") + '</tbody></table>'
        responses = iter([first, second])
        requests = []

        def fetch(request: urllib.request.Request) -> str:
            requests.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual([r["titulo"] for r in result.anuncios], ["Bando sobre agua", "Convocatoria de empleo"])
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)

    def test_archive_parser_keeps_non_urbanism_notice_and_original_category(self):
        records = parse_archive_page([{
            "id": 88,
            "link": "https://torrecaballeros.net/convocatoria-empleo/",
            "date": "2026-12-01T10:00:00",
            "title": {"rendered": "Convocatoria de empleo"},
            "excerpt": {"rendered": "<p>Dos puestos disponibles</p>"},
            "content": {"rendered": '<p>Bases.</p><a href="https://torrecaballeros.net/files/bases.pdf">Bases</a>'},
            "categories": [7],
        }], {7: "Empleo público"})
        record = records[0]
        self.assertEqual(record["id"], "torrecaballeros-web-88")
        self.assertEqual(record["fecha_publicacion"], "2026-12-01")
        self.assertEqual(record["categoria"], "Empleo público")
        self.assertEqual(record["descripcion"], "Dos puestos disponibles")
        self.assertEqual(record["adjuntos"][0]["url"], "https://torrecaballeros.net/files/bases.pdf")

    def test_archive_reader_follows_all_pages(self):
        pages = {
            1: ([{"id": 1, "link": "https://torrecaballeros.net/a/", "title": {"rendered": "Bando"}, "categories": [2]}], 2),
            2: ([{"id": 2, "link": "https://torrecaballeros.net/b/", "title": {"rendered": "Pleno"}, "categories": [2]}], 2),
        }
        visited = []

        def fetch_page(page):
            visited.append(page)
            return pages[page]

        categories_response = type("Response", (), {
            "raise_for_status": lambda self: None,
            "json": lambda self: [{"id": 2, "name": "Avisos"}],
        })()
        with patch("municipio.adapters.torrecaballeros.requests.get", return_value=categories_response):
            result = read_municipal_archive(fetch_page=fetch_page)
        self.assertEqual(visited, [1, 2])
        self.assertEqual([r["id"] for r in result.anuncios], ["torrecaballeros-web-1", "torrecaballeros-web-2"])
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
