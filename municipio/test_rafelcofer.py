"""Deterministic tests for Rafelcofer's official notice capture setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://rafelcofer.sedelectronica.es/board/"


def row(title: str, doc_id: str) -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">Avisos</td>'
        '<td><a href="/preview-document/' + doc_id + '">document</a></td></tr>'
    )


class RafelcoferNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        notice = parse_rows(row("Aprovació de subvenció escolar", "11111111-1111-1111-1111-111111111111"), BOARD)
        self.assertEqual(len(notice), 1)
        self.assertEqual(notice[0]["titulo"], "Aprovació de subvenció escolar")
        self.assertEqual(notice[0]["categoria"], "Avisos")
        self.assertTrue(notice[0]["url"].startswith("https://rafelcofer.sedelectronica.es/preview-document/"))

    def test_reads_more_than_one_page_without_filtering_categories(self):
        next_href = "/board/?wicket:interface=:0:board:panel:more:link::IBehaviorListener:0"
        page1 = row("Borsa de treball de neteja", "11111111-1111-1111-1111-111111111111")
        page1 += '<a class="more_results" href="#" onclick="wicketAjaxGet(\'' + next_href + '\')">Mostrar más</a>'
        page2 = row("Aprovació de subvenció escolar", "22222222-2222-2222-2222-222222222222")
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return page1 if len(calls) == 1 else page2

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Borsa de treball de neteja", "Aprovació de subvenció escolar"])


if __name__ == "__main__":
    unittest.main()
