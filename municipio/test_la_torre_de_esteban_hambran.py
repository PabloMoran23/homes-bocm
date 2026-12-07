"""Deterministic tests for the La Torre de Esteban Hambrán notice reader."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://latorredestebanhambran.sedelectronica.es/board/"


def row(doc_id: str, title: str, extra: str = "") -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_description">Descripción</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td>'
        + extra
        + "</tr>"
    )


class LaTorreBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        doc_id = "12345678-1234-1234-1234-123456789abc"
        records = parse_rows(row(doc_id, "BANDO DE FIESTAS PATRONALES"), BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "BANDO DE FIESTAS PATRONALES")
        self.assertEqual(records[0]["expediente"], "EXP-1")
        self.assertEqual(
            records[0]["url"],
            "https://latorredestebanhambran.sedelectronica.es/preview-document/" + doc_id,
        )

    def test_reads_second_page_and_deduplicates(self):
        first_id = "12345678-1234-1234-1234-123456789abc"
        second_id = "22345678-1234-1234-1234-123456789abc"
        first = (
            '<table><tbody>' + row(first_id, "BANDO DE FIESTAS") + "</tbody></table>"
            '<a class="more_results" href="/next" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        second = '<ajax-response>' + row(first_id, "BANDO DE FIESTAS") + row(second_id, "ACTA DE PLENO") + "</ajax-response>"
        responses = iter([first, second])
        result = read_board(BOARD, fetch=lambda request: next(responses), delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({item["titulo"] for item in result.anuncios}, {"BANDO DE FIESTAS", "ACTA DE PLENO"})


if __name__ == "__main__":
    unittest.main()
