from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://fuentedepedronaharro.sedelectronica.es/board/"


def row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">12/2026</td>'
        '<td class="class_folderName">Tablón municipal</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Aviso público</td>'
        '<td class="class_dateFrom">04/12/2026</td></tr>'
    )


class FuenteDePedroNaharroParserTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_source_metadata(self):
        html = row("8f268189-2ffd-429b-a37a-b0b52485e0cf", "ANUNCIO APROBACIÓN DEFINITIVA MODIFICACIÓN DE CRÉDITOS")
        parsed = parse_rows(html, BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "ANUNCIO APROBACIÓN DEFINITIVA MODIFICACIÓN DE CRÉDITOS")
        self.assertEqual(parsed[0]["categoria"], "Anuncios")
        self.assertEqual(parsed[0]["procedimiento"], "Tablón municipal")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(parsed[0]["url"], BOARD.replace("/board/", "/preview-document/8f268189-2ffd-429b-a37a-b0b52485e0cf"))

    def test_shared_reader_collects_multiple_pages(self):
        first = (
            row("8f268189-2ffd-429b-a37a-b0b52485e0cf", "Aviso municipal")
            + '<div id="pager"><a class="more_results" '
            'onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a></div>'
        )
        second = row("7de07e50-a4f4-4426-ba38-2f683da601a9", "Convocatoria de empleo")
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(calls, [BOARD, "https://fuentedepedronaharro.sedelectronica.es/next-page"])


if __name__ == "__main__":
    unittest.main()
