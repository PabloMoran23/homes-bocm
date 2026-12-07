from __future__ import annotations

import unittest
from unittest.mock import patch
from types import SimpleNamespace
from urllib.request import Request

from municipio.adapters.coca import CocaAyuntamientoAdapter, category_board_urls
from municipio.gestiona_board import BoardResult, read_board


BOARD = "https://coca.sedelectronica.es/board/"
DOC_A = "11111111-1111-4111-8111-111111111111"
DOC_B = "22222222-2222-4222-8222-222222222222"


def row(doc_id: str, title: str, category: str, date: str = "06/12/2026") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="https://coca.sedelectronica.es/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class CocaAdapterTests(unittest.TestCase):
    def test_sitemap_finds_all_official_category_pages_and_ignores_external_links(self):
        html = '''<a href="/board/">Tablón</a>
            <a href="/board/975040b6-f59b-11de-b600-00237da12c6a">Anuncios</a>
            <a href="https://other.example/board/abcd">External</a>'''
        self.assertEqual(category_board_urls(html), [
            BOARD,
            "https://coca.sedelectronica.es/board/975040b6-f59b-11de-b600-00237da12c6a",
        ])

    def test_aggregates_categories_and_deduplicates_shared_document_ids(self):
        sitemap = '<a href="/board/974e6d5e-f59b-11de-b600-00237da12c6a">Bandos</a>'
        main_row = {"id": "gestiona-a", "titulo": "Bando", "url": "https://coca.sedelectronica.es/preview-document/a"}
        adapter = CocaAyuntamientoAdapter("coca")
        response = SimpleNamespace(text=sitemap, raise_for_status=lambda: None)
        with patch("municipio.adapters.coca.requests.get", return_value=response), patch(
            "municipio.adapters.coca.read_board",
            side_effect=[
                BoardResult(BOARD, [main_row], 2, False),
                BoardResult(BOARD + "974e6d5e-f59b-11de-b600-00237da12c6a", [dict(main_row)], 0, False),
            ],
        ) as reader:
            result = adapter.read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(reader.call_count, 2)

    def test_shared_reader_captures_non_urbanism_notice_across_pages(self):
        first = (
            '<table><tbody>' + row(DOC_A, "BANDO DE FIESTAS", "Bandos") + '</tbody></table>'
            '<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'../?page=2\',null)">Mostrar más</button></div>'
        )
        second = '<table><tbody>' + row(DOC_B, "Aprobación inicial del plan", "Urbanismo") + '</tbody></table>'
        visited: list[str] = []

        def fake_fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual([x["categoria"] for x in result.anuncios], ["Bandos", "Urbanismo"])
        self.assertEqual([x["fecha_publicacion"] for x in result.anuncios], ["2026-12-06", "2026-12-06"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(visited), 2)


if __name__ == "__main__":
    unittest.main()
