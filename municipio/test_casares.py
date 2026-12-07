"""Deterministic tests for Casares's shared Gestiona board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://casares.sedelectronica.es/board/"


def row(doc: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">01/12/2026</td>'
        '<td><a href="/preview-document/' + doc + '">Documento</a></td></tr>'
    )


class CasaresBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        markup = row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo Público")
        result = parse_rows(markup, BOARD)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["categoria"], "Empleo Público")
        self.assertEqual(result[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(result[0]["url"], "https://casares.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_follows_additional_page(self):
        first = (
            '<table id="table"><tbody>' +
            row("11111111-1111-4111-8111-111111111111", "Aviso municipal", "Anuncios") +
            '</tbody></table><a class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'/board?ajax=1\')">Mostrar más</a>'
        )
        second = '<ajax-response><component id="table"><![CDATA[' + row(
            "22222222-2222-4222-8222-222222222222", "Convocatoria de empleo", "Empleo Público"
        ) + ']]></component></ajax-response>'
        visited = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("Empleo Público", [r["categoria"] for r in result.anuncios])


if __name__ == "__main__":
    unittest.main()
