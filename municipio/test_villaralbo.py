"""Deterministic tests for Villaralbo's Gestiona board configuration."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://villaralbo.sedelectronica.es/board/"


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">'
        + title
        + '</a></td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Bandos</td>'
        '<td class="class_description">Aviso municipal</td>'
        '<td class="class_dateFrom">02/02/2019</td></tr>'
    )


class VillaralboBoardTests(unittest.TestCase):
    def test_non_urban_notice_is_retained_with_source_metadata(self):
        page = _row("a3ae36ab-d83b-48c7-9f2e-0e0e43180d32", "Bando abastecimiento")
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2019-02-02")
        self.assertEqual(rows[0]["url"], "https://villaralbo.sedelectronica.es/preview-document/a3ae36ab-d83b-48c7-9f2e-0e0e43180d32")

    def test_reader_follows_next_page_and_completes_hidden_pager(self):
        first = (
            '<table><tr><td class="class_name"><a href="/preview-document/11111111-1111-1111-1111-111111111111">'
            'Convocatoria empleo</a></td><td class="class_dateFrom">02/02/2019</td></tr></table>'
            '<div id="pager" class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Más</div>'
        )
        last = (
            '<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
            '<component id="results"><![CDATA['
            '<table><tr><td class="class_name"><a href="/preview-document/22222222-2222-2222-2222-222222222222">'
            'Ordenanza de caminos</a></td><td class="class_dateFrom">03/02/2019</td></tr></table>'
            ']]></component></ajax-response>'
        )
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else last

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Convocatoria empleo", "Ordenanza de caminos"])


if __name__ == "__main__":
    unittest.main()
