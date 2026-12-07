"""Deterministic tests for Salar's Gestiona notice capture configuration."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, description: str, date: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{document_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        f'<td class="class_description">{description}</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class SalarBoardTests(unittest.TestCase):
    def test_reads_non_urban_planning_notice_and_next_page(self) -> None:
        board = "https://salar.sedelectronica.es/board/"
        first = (
            '<table><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Selección de personal", "02/12/2026")
            + '</tbody></table><a class="more_results" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        second = (
            '<table><tbody>'
            + _row("22222222-2222-4222-8222-222222222222", "Bando de fiestas", "Aviso municipal", "03/12/2026")
            + '</tbody></table>'
        )
        calls: list[str] = []

        def fetch(request):
            calls.append(request.full_url)
            return first if request.full_url == board else second

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(calls, [board, "https://salar.sedelectronica.es/next"])
        employment = next(row for row in result.anuncios if row["titulo"] == "Convocatoria de empleo")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-02")
        self.assertEqual(employment["categoria"], "Anuncios")
        self.assertEqual(employment["procedimiento"], "Procedimiento Genérico")
        self.assertIn("salar.sedelectronica.es/preview-document/", employment["url"])


if __name__ == "__main__":
    unittest.main()
