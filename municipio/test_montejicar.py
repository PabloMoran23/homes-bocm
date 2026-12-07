"""Deterministic tests for Montejícar's Gestiona notice board integration."""
from __future__ import annotations

import unittest
from pathlib import Path

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://montejicar.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str, folder: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{folder}</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def page(record: str, more: str = "") -> str:
    return f'<table>{record}</table>{more}'


class MontejicarBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        html = page(row(
            "1ad2b1a2-ae0d-4e0e-925b-34c9b1914a00",
            "ANUNCIO BASES BOP",
            "Empleo Público",
            "08/10/2026",
            "187/2026",
        ))
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice["titulo"], "ANUNCIO BASES BOP")
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["fecha_publicacion"], "2026-10-08")
        self.assertEqual(notice["expediente"], "187/2026")
        self.assertEqual(notice["url"], "https://montejicar.sedelectronica.es/preview-document/1ad2b1a2-ae0d-4e0e-925b-34c9b1914a00")

    def test_reader_collects_multiple_pages_and_preserves_generic_notice(self):
        first_more = '<div id="pager" class="more_results"><a href="/page-2" onclick="wicketAjaxGet(\'/page-2\')">Más</a></div>'
        second_more = '<div id="pager" class="more_results"><a href="/page-3" onclick="wicketAjaxGet(\'/page-3\')">Más</a></div>'
        first = page(row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "ANUNCIO BASES", "Empleo Público", "08/10/2026", "187/2026"), first_more)
        second = page(row("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "LISTA DEFINITIVA DE CANDIDATOS A JURADO", "Anuncios", "20/01/2025", "133/2024"), second_more)
        final = '<ajax-response><component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;</component></ajax-response>'
        responses = {"/board/": first, "/page-2": second, "/page-3": final}
        visited: list[str] = []

        def fetch(request):
            visited.append(request.full_url)
            return responses[request.full_url.removeprefix("https://montejicar.sedelectronica.es")]

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2025-01-20")
        self.assertEqual(len(visited), 3)


if __name__ == "__main__":
    unittest.main()
