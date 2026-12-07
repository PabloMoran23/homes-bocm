"""Deterministic tests for the Usagre municipal notice source configuration."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://usagre.sedelectronica.es/board/"


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">06/11/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class UsagreBoardTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_source_metadata(self):
        page = '<table>' + _row(
            "11111111-1111-4111-8111-111111111111", "Bases ayudas material escolar"
        ) + "</table>"
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Bases ayudas material escolar")
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(row["fecha_publicacion"], "2026-11-06")
        self.assertTrue(row["url"].startswith("https://usagre.sedelectronica.es/preview-document/"))

    def test_reads_more_page_and_deduplicates_union(self):
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "Notice one") + '</table>'
            '<a id="results" class="more_results" onclick="wicketAjaxGet(\'/wicket/page1\')">Mostrar más</a>'
        )
        second = (
            '<ajax-response><component id="results"><![CDATA['
            '<table>' + _row("22222222-2222-4222-8222-222222222222", "Notice two") + '</table>'
            ']]></component></ajax-response>'
        )
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Notice one", "Notice two"})


if __name__ == "__main__":
    unittest.main()
