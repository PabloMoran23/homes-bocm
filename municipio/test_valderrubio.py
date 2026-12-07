"""Deterministic contract tests for the Valderrubio Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://ayuntamientodevalderrubio.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{doc_id}"></a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Municipal</td>
    <td class="class_boardCategory">{category}</td><td class="class_dateFrom">{date}</td></tr>'''


class ValderrubioBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_original_metadata(self):
        html = row("11111111-1111-4111-8111-111111111111", "Convocatoria bolsa de empleo", "Empleo", "02/12/2026")
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria bolsa de empleo")
        self.assertEqual(records[0]["categoria"], "Empleo")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(records[0]["url"], BOARD.replace("/board/", "/preview-document/11111111-1111-4111-8111-111111111111"))

    def test_reads_all_pages_and_deduplicates(self):
        first = (row("11111111-1111-4111-8111-111111111111", "Convocatoria bolsa", "Empleo", "02/12/2026") +
                 '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/more-2\')">Más</a>')
        second = '<ajax-response><component id="rows">' + row(
            "22222222-2222-4222-8222-222222222222", "Convocatoria pleno", "Órganos de gobierno", "03/12/2026"
        ) + '</component></ajax-response>'
        responses = iter((first, second))
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r["titulo"] for r in result.anuncios], ["Convocatoria bolsa", "Convocatoria pleno"])


if __name__ == "__main__":
    unittest.main()
