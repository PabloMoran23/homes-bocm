"""Deterministic contract tests for the Tejeda Gestiona board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://tejeda.sedelectronica.es/board/"
DOC1 = "11111111-1111-4111-8111-111111111111"
DOC2 = "22222222-2222-4222-8222-222222222222"


def row(doc_id: str, title: str, date: str, category: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_dateFrom">{date}</td><td class="class_boardCategory">{category}</td></tr>'''


class TejedaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_following_page(self):
        first = f'''<table>{row(DOC1, "Bando de cierre de calle", "14/11/2026", "Bandos")}</table>
        <a class="more_results" href="javascript:wicketAjaxGet('/board?x=2')">Más publicaciones</a>'''
        second = f'''<table>{row(DOC2, "Anuncio de cobranza IAE", "09/07/2026", "Anuncios")}</table>'''
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Bando de cierre de calle", "Anuncio de cobranza IAE"])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-14")
        self.assertTrue(result.anuncios[1]["id"].startswith("gestiona-"))
        self.assertEqual(result.anuncios[1]["categoria"], "Anuncios")


if __name__ == "__main__":
    unittest.main()
