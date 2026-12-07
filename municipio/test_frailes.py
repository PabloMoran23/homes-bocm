"""Deterministic contract tests for Frailes' shared Gestiona notice reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://frailes.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class FrailesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = _row(
            "32dfff90-eb3e-432a-b2fc-2932bcb952f8",
            "Convocatoria de empleo temporal",
            "Empleo Público",
            "04/12/2026",
        )
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(
            rows[0]["url"],
            "https://frailes.sedelectronica.es/preview-document/32dfff90-eb3e-432a-b2fc-2932bcb952f8",
        )

    def test_all_pages_are_followed_and_union_deduplicated(self):
        doc1 = "32dfff90-eb3e-432a-b2fc-2932bcb952f8"
        doc2 = "5d1edf30-ac0b-45fa-b6fa-ea1a0831053b"
        first = (
            '<div id="board">' + _row(doc1, "Aviso municipal", "Otros", "04/12/2026")
            + '<a class="more_results" onclick="wicketAjaxGet(\'/board/?wicket:interface=next\')">Mostrar más</a></div>'
        )
        second = (
            '<div id="board">' + _row(doc1, "Aviso municipal", "Otros", "04/12/2026")
            + _row(doc2, "Aprobación inicial del presupuesto", "Hacienda", "03/12/2026")
            + '<div id="pager" style="display:none"></div></div>'
        )
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["categoria"], "Hacienda")


if __name__ == "__main__":
    unittest.main()
