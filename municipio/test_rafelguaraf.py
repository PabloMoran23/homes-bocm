"""Deterministic parser and pagination coverage for Rafelguaraf's Gestiona board."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://rafelguaraf.sedelectronica.es/board/"


def row(document_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Calendari Fiscal</td>'
        '<td class="class_boardCategory">Edictes</td>'
        '<td class="class_description">Publicació municipal</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<a href="/preview-document/' + document_id + '">document</a></tr>'
    )


class RafelguarafBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        document_id = "11111111-1111-4111-8111-111111111111"
        records = parse_rows(row(document_id, "Calendari Fiscal 2027"), BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["titulo"], "Calendari Fiscal 2027")
        self.assertEqual(record["categoria"], "Edictes")
        self.assertEqual(record["procedimiento"], "Calendari Fiscal")
        self.assertEqual(record["fecha_publicacion"], "2026-12-02")
        self.assertEqual(
            record["url"],
            "https://rafelguaraf.sedelectronica.es/preview-document/" + document_id,
        )
        self.assertTrue(record["id"].startswith("gestiona-"))

    def test_reader_visits_multiple_wicket_pages(self):
        first = (
            '<a id="pager" class="more_results" '
            'onclick="wicketAjaxGet(\'/page-two\')">Mostrar más</a>'
            + row("11111111-1111-4111-8111-111111111111", "Calendari Fiscal 2027")
        )
        second = (
            '<a id="pager2" class="more_results" '
            'onclick="wicketAjaxGet(\'/page-three\')">Mostrar más</a>'
            + row("22222222-2222-4222-8222-222222222222", "Bando de fiestas")
        )
        last = (
            '<ajax-response>'
            '<component id="rows"><![CDATA['
            + row("33333333-3333-4333-8333-333333333333", "Aviso de corte de agua")
            + ']]></component>'
            '<component id="pager2">&lt;div id="pager2" style="display:none"&gt;&lt;/div&gt;</component>'
            '</ajax-response>'
        )
        replies = iter((first, second, last))
        visited = []

        def fetch(request: urllib.request.Request) -> str:
            visited.append(request.full_url)
            return next(replies)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(visited), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], [
            "Calendari Fiscal 2027", "Bando de fiestas", "Aviso de corte de agua"
        ])


if __name__ == "__main__":
    unittest.main()
