"""Deterministic checks for Perafort's public notice capture configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board

BOARD = "https://perafort.eadministracio.cat/board/"


def row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procediment</td>'
        '<td class="class_boardCategory">Anuncis</td>'
        '<td class="class_description">Descripció</td>'
        '<td class="class_dateFrom">05/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '">document</a></tr>'
    )


class PerafortBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = row("11111111-1111-4111-8111-111111111111", "Política d'ús del Canal de WhatsApp")
        parsed = parse_rows(page, BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Política d'ús del Canal de WhatsApp")
        self.assertEqual(parsed[0]["categoria"], "Anuncis")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-05")
        self.assertTrue(parsed[0]["url"].startswith("https://perafort.eadministracio.cat/preview-document/"))

    def test_reader_follows_multiple_pages_and_deduplicates(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        initial = (
            '<div class="AdvertisementBoardListPanel">' + row(first_id, "Anunci inicial")
            + '<a class="more_results" id="pager" href="/next" onclick="wicketAjaxGet(\'/next\')">more</a>'
        )
        second = '<ajax-response>' + row(second_id, "Anunci següent") + '</ajax-response>'
        requests = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            return initial if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({a["titulo"] for a in result.anuncios}, {"Anunci inicial", "Anunci següent"})


if __name__ == "__main__":
    unittest.main()
