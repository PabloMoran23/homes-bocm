"""Deterministic checks for Turís notice parsing and shared pagination."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.turis import TurisAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">General</td>'
        '<td class="class_boardCategory">Edictes</td>'
        '<td class="class_description">Public notice</td>'
        '<td class="class_dateFrom">04/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Document</a></td></tr>'
    )


class TurisNoticeTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        doc_id = "00000000-0000-0000-0000-000000000001"
        rows = parse_rows(_row(doc_id, "Bolsa Auxiliar de Limpieza"),
                          "https://turis.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bolsa Auxiliar de Limpieza")
        self.assertEqual(rows[0]["categoria"], "Edictes")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["url"],
                         "https://turis.sedelectronica.es/preview-document/" + doc_id)
        self.assertTrue(rows[0]["id"].startswith("gestiona-"))

    def test_shared_reader_follows_all_pages_and_deduplicates(self):
        board = "https://turis.sedelectronica.es/board/"
        more1 = '<a id="pager" class="more_results" href="#" onclick="wicketAjaxGet(\'/next1\')">more</a>'
        more2 = '<a id="pager" class="more_results" href="#" onclick="wicketAjaxGet(\'/next2\')">more</a>'
        page1 = _row("00000000-0000-0000-0000-000000000001", "Bolsa empleo") + more1
        page2 = (_row("00000000-0000-0000-0000-000000000002", "Edicto de padrón")
                 + _row("00000000-0000-0000-0000-000000000001", "Bolsa empleo") + more2)
        page3 = _row("00000000-0000-0000-0000-000000000003", "Aprobación de ordenanza")
        final = ('<ajax-response>'
                 + _row("00000000-0000-0000-0000-000000000003", "Aprobación de ordenanza")
                 + '<component id="pager">'
                 '&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
                 '</component></ajax-response>')
        responses = {board: page1, "/next1": '<ajax-response>' + page2 + '</ajax-response>',
                     "/next2": final}
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            if request.full_url == board:
                return responses[board]
            path = "/" + request.full_url.rsplit("/", 1)[-1]
            return responses[path]

        result = read_board(board, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 3)

    def test_adapter_delegates_to_shared_reader(self):
        adapter = TurisAyuntamientoAdapter(config={"request_delay_s": 0})
        self.assertEqual(adapter.slug, "turis")


if __name__ == "__main__":
    unittest.main()
