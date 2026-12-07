"""Deterministic tests for Cuadros's official announcement capture setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, procedure: str) -> str:
    return (
        '<table><tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        f'<td class="class_folderCode">{doc_id}</td>'
        f'<td class="class_folderName">{procedure}</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_dateFrom">03/12/2026</td></tr></table>'
    )


class CuadrosBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_continues_to_next_page(self) -> None:
        board = "https://cuadros.sedelectronica.es/board/"
        first = (
            _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo", "Selección")
            + '<a class="more_results" onclick="wicketAjaxGet(\'/board/page-2\')">Mostrar más</a>'
        )
        second = _row(
            "22222222-2222-4222-8222-222222222222",
            "Aprobación inicial del plan", "Urbanismo", "Planeamiento",
        )
        requests: list[str] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if request.full_url == board else second

        result = read_board(board, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Convocatoria de empleo", "Aprobación inicial del plan",
        ])
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo")
        self.assertEqual(result.anuncios[0]["procedimiento"], "Selección")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-03")


if __name__ == "__main__":
    unittest.main()
