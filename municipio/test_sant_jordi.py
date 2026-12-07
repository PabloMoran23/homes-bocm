"""Deterministic contract tests for the Sant Jordi Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://santjordi.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="https://santjordi.sedelectronica.es/preview-document/{doc_id}">{title}</a>'
        '</td><td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">02/12/2026</td></tr>'
    )


class SantJordiBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_followup_page(self):
        first = (
            _row("0be85141-8fbe-4610-84a0-bc8e0d21b3c2", "Aviso de elecciones", "Anuncios")
            + '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        second = _row("3d5d4d8f-722b-4ff0-8dc5-a3fdd79c1a18", "Modificación del plan", "Urbanismo")
        responses = iter((first, second))
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Aviso de elecciones", "Modificación del plan"])
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")
        self.assertTrue(all(row["id"].startswith("gestiona-") for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
