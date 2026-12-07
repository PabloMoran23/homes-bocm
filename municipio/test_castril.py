"""Deterministic tests for Castril's board and official planning document parser."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.castril import parse_pgou_documents
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title +
        '</td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Otros</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Public notice</td>'
        '<td class="class_dateFrom">06/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">document</a></td></tr>'
    )


class CastrilBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_catalog_metadata(self):
        page = _row("b6cc8c1b-344f-4616-9d9c-abadc7f48f2a", "Lista candidatos Jurado", "Anuncios")
        records = parse_rows(page, "https://castril.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Lista candidatos Jurado")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["procedimiento"], "Otros")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-06")

    def test_reads_all_pages_from_gestiona_show_more(self):
        first_id = "b6cc8c1b-344f-4616-9d9c-abadc7f48f2a"
        second_id = "b2d1e29e-2502-497c-8f04-fe096154b2e8"
        first = (
            '<table>' + _row(first_id, "046-CASTRIL") + '</table>'
            '<div class="more_results" id="pager"><a onclick="wicketAjaxGet(\'/next?x=abc\')">more</a></div>'
        )
        second = '<ajax-response><component id="results">' + _row(second_id, "ANUNCIO DE EMPLEO") + '</component></ajax-response>'
        calls = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://castril.sedelectronica.es/board/", fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "ANUNCIO DE EMPLEO")

    def test_pgou_parser_deduplicates_document_ids(self):
        doc_id = "9f07ac7e-e898-4f0b-841f-817b5720eecd"
        page = (
            f'<a href="/preview-document/{doc_id}">INFORME TECNICO AI PGOU</a>'
            f'<a href="https://castril.sedelectronica.es/preview-document/{doc_id}">same</a>'
        )
        rows = parse_pgou_documents(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], doc_id)
        self.assertTrue(rows[0]["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
