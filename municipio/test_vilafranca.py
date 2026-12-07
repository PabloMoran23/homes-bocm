"""Deterministic tests for the Vilafranca Gestiona board configuration."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://vilafranca.sedelectronica.es/board"
DOC_JOB = "11111111-1111-4111-8111-111111111111"
DOC_BUDGET = "22222222-2222-4222-8222-222222222222"


def _row(document_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_folderCode">EXP-2026</td>'
        '<td class="class_description">Publicació municipal</td>'
        f'<td><a href="/preview-document/{document_id}">Document</a></td></tr>'
    )


class VilafrancaBoardTests(unittest.TestCase):
    def test_parse_keeps_non_urbanism_employment_notice(self) -> None:
        page = _row(DOC_JOB, "Convocatoria de empleo municipal", "Empleo público")

        rows = parse_rows(page, BOARD)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo municipal")
        self.assertEqual(rows[0]["categoria"], "Empleo público")
        self.assertEqual(rows[0]["expediente"], "EXP-2026")
        self.assertEqual(rows[0]["url"], f"https://vilafranca.sedelectronica.es/preview-document/{DOC_JOB}")
        self.assertIsNone(rows[0].get("fecha_publicacion"))

    def test_reader_follows_show_more_and_returns_both_pages(self) -> None:
        first = (
            '<table>' + _row(DOC_JOB, "Convocatoria de empleo municipal", "Empleo público") + '</table>'
            '<a class="more_results" id="more" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = '<table>' + _row(DOC_BUDGET, "Aprobación inicial del presupuesto", "Hacienda") + '</table>'
        requested: list[str] = []

        def fake_fetch(request):
            requested.append(request.full_url)
            if request.full_url == BOARD:
                return first
            if request.full_url == "https://vilafranca.sedelectronica.es/next":
                return second
            self.fail(f"Unexpected page requested: {request.full_url}")

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)

        self.assertEqual(requested, [BOARD, "https://vilafranca.sedelectronica.es/next"])
        self.assertEqual(result.board_url, BOARD)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {DOC_JOB, DOC_BUDGET})


if __name__ == "__main__":
    unittest.main()
