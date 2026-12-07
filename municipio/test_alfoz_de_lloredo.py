"""Deterministic coverage for Alfoz de Lloredo's shared Gestiona board path."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://alfozdelloredo.sedelectronica.es/board/"


def _row(doc_id: str, title: str, procedure: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class AlfozDeLloredoBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        html = _row(
            "11111111-1111-4111-8111-111111111111",
            "BANDO CONTENEDOR PLASTICO GANADERO FECHAS 2026",
            "Servicios Públicos",
            "Bandos",
        )
        (notice,) = parse_rows(html, BOARD)
        self.assertEqual(notice["titulo"], "BANDO CONTENEDOR PLASTICO GANADERO FECHAS 2026")
        self.assertEqual(notice["procedimiento"], "Servicios Públicos")
        self.assertEqual(notice["categoria"], "Bandos")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_reader_follows_next_page(self):
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "Bando", "Avisos", "Bandos") + '</table>'
            '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/board/page2\')">Mostrar más</a>'
        )
        second = '<table>' + _row(
            "22222222-2222-4222-8222-222222222222", "Calendario fiscal", "Calendario Fiscal", "Anuncios"
        ) + '</table>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
