"""Tests for the Congosto municipal capture configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="https://congosto.sedelectronica.es/preview-document/{doc_id}">{title}</a>'
        '</td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Aviso municipal</td>'
        '<td class="class_dateFrom">06/10/2026</td></tr>'
    )


class CongostoBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        rows = parse_rows(_row("11111111-1111-4111-8111-111111111111", "Anuncio de cobranza"),
                          "https://congosto.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Anuncio de cobranza")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-06")
        self.assertIn("/preview-document/", rows[0]["url"])

    def test_reader_follows_additional_board_page(self):
        first = (
            '<table><tbody>' + _row("11111111-1111-4111-8111-111111111111", "Acta municipal")
            + '</tbody></table><a id="more" class="more_results" '
            'href="javascript:wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = '<ajax-response><component id="rows"><![CDATA[' + (
            '<table><tbody>' + _row("22222222-2222-4222-8222-222222222222", "Aviso vecinal")
            + '</tbody></table>'
        ) + ']]></component></ajax-response>'
        calls: list[Request] = []

        def fetch(request: Request) -> str:
            calls.append(request)
            return first if len(calls) == 1 else second

        result = read_board("https://congosto.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Acta municipal", "Aviso vecinal"])


if __name__ == "__main__":
    unittest.main()
