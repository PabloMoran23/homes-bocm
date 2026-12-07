"""Deterministic tests for the Viso del Marqués Gestiona board configuration."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://visodelmarques.sedelectronica.es/board/"


def _row(document_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/preview-document/{document_id}">Documento</a></td></tr>'''


class VisoBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        page = _row(
            "49993809-eee8-4a90-9859-e82fa074dadf",
            "Bases Plan Empleo 2026 Diputación",
            "Empleo Público",
            "13/11/2026",
        )
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bases Plan Empleo 2026 Diputación")
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-13")
        self.assertEqual(
            rows[0]["url"],
            "https://visodelmarques.sedelectronica.es/preview-document/49993809-eee8-4a90-9859-e82fa074dadf",
        )

    def test_shared_reader_follows_more_pages_and_deduplicates(self):
        doc1 = "49993809-eee8-4a90-9859-e82fa074dadf"
        doc2 = "7429a2af-aacd-406a-8f87-fcd0bbb5028e"
        first = f'''<table>{_row(doc1, "Bases Plan Empleo 2026 Diputación", "Empleo Público", "13/11/2026")}</table>
        <a class="more_results" id="more" href="#" onclick="wicketAjaxGet('/next')">Más</a>'''
        second = f'''<table>{_row(doc1, "Bases Plan Empleo 2026 Diputación", "Empleo Público", "13/11/2026")}
        {_row(doc2, "Aprobación definitiva de ordenanza fiscal", "Anuncios", "12/11/2026")}</table>'''
        responses = iter((first, second))

        result = read_board(BOARD, delay_s=0, fetch=lambda request: next(responses))

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {row["documento_id"] for row in result.anuncios},
            {doc1, doc2},
        )


if __name__ == "__main__":
    unittest.main()
