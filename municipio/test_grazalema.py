"""Deterministic contract tests for the Grazalema shared Gestiona capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://grazalema.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str, *, category: str = "Anuncios") -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{doc_id[:4]}/2026</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def page(rows: str, next_url: str | None = None) -> str:
    more = (f'''<div class="more_results" id="pager"><button onclick="wicketAjaxGet('{next_url}')">Mostrar más</button></div>'''
            if next_url else "")
    return f'<table>{rows}</table>{more}'


class GrazalemaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_without_filtering(self) -> None:
        doc = "11111111-1111-4111-8111-111111111111"
        html = page(row(doc, "BANDO DE FIESTAS", "06/12/2026", category="Bandos"))
        result = read_board(BOARD, fetch=lambda request: html, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "BANDO DE FIESTAS")
        self.assertEqual(result.anuncios[0]["categoria"], "Bandos")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-06")
        self.assertFalse(result.truncated)

    def test_follows_all_wicket_pages_and_finishes_at_empty_pager(self) -> None:
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            if len(calls) == 1:
                return page(row(first_id, "ANUNCIO DE EMPLEO", "01/12/2026"), "../?page=2")
            if len(calls) == 2:
                return page(row(second_id, "BANDO DE FIESTAS", "02/12/2026", category="Bandos"), "../?page=3")
            return ('<ajax-response><component id="pager">'
                    '<![CDATA[<div id="pager" style="display:none"></div>]]>'
                    '</component></ajax-response>')

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(len(calls), 3)
        self.assertFalse(result.truncated)
        self.assertEqual([item["titulo"] for item in result.anuncios], ["ANUNCIO DE EMPLEO", "BANDO DE FIESTAS"])


if __name__ == "__main__":
    unittest.main()
