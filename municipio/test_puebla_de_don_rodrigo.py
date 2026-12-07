"""Deterministic checks for the official Gestiona notice board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://puebladedonrodrigo.sedelectronica.es/board/"


def row(doc_id: str, title: str, *, category: str = "", procedure: str = "") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-2026/01</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '">PDF</a></tr>'
    )


class PueblaDeDonRodrigoBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        html = row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo público",
            category="Empleo",
            procedure="Selección de personal",
        )
        [notice] = parse_rows(html, BOARD)
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["procedimiento"], "Selección de personal")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertTrue(notice["url"].startswith("https://puebladedonrodrigo.sedelectronica.es/"))

    def test_reader_follows_show_more_and_returns_union(self):
        first = (
            row("11111111-1111-4111-8111-111111111111", "Bando de fiestas")
            + '<div class="more_results"><a href="#" onclick="wicketAjaxGet(\'/board/page?x=1\')">Más</a></div>'
        )
        second = row("22222222-2222-4222-8222-222222222222", "Licitación municipal")
        requests = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Bando de fiestas", "Licitación municipal"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(requests), 2)


if __name__ == "__main__":
    unittest.main()
