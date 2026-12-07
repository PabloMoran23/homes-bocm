"""Deterministic tests for the Torres de Segre Gestiona configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://torressegre.eadministracio.cat/board"


def row(doc_id: str, title: str, category: str, day: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción</td>
    <td class="class_dateFrom">{day}/12/2026</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class TorresDeSegreNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Recursos Humanos", "01")
        parsed = parse_rows(page, BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(parsed[0]["categoria"], "Recursos Humanos")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(parsed[0]["url"], "https://torressegre.eadministracio.cat/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_follows_next_page_and_unions_all_notices(self):
        first = row("11111111-1111-4111-8111-111111111111", "Aviso municipal", "Anuncis", "01") + '''
        <a class="more_results" href="#" onclick="wicketAjaxGet('/next?page=2')">Más</a>'''
        second = row("22222222-2222-4222-8222-222222222222", "Tasa municipal", "Tributs", "02")
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["categoria"] for notice in result.anuncios}, {"Anuncis", "Tributs"})


if __name__ == "__main__":
    unittest.main()
