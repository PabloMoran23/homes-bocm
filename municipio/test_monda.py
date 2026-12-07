"""Deterministic tests for Monda's shared Gestiona notice-board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://monda.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento de prueba</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de prueba</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _page(row: str, more: bool) -> str:
    pager = '''<div class="more_results" id="pager"><button onclick="wicketAjaxGet('../?x=next',null,null)">Mostrar más</button></div>''' if more else ""
    return f"<table>{row}</table>{pager}"


class MondaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self) -> None:
        html = _page(
            _row("11111111-1111-4111-8111-111111111111", "Anuncio de cobranza", "Anuncios", "17/11/2026"),
            False,
        )
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        row = records[0]
        self.assertEqual(row["titulo"], "Anuncio de cobranza")
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["fecha_publicacion"], "2026-11-17")
        self.assertEqual(row["url"], "https://monda.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")
        self.assertEqual(row["procedimiento"], "Procedimiento de prueba")
        self.assertEqual(row["descripcion"], "Descripción de prueba")

    def test_shared_reader_follows_pagination_and_unions_all_categories(self) -> None:
        page1 = _page(
            _row("11111111-1111-4111-8111-111111111111", "Anuncio de cobranza", "Anuncios", "17/11/2026"),
            True,
        )
        page2 = _page(
            _row("22222222-2222-4222-8222-222222222222", "Bolsa de empleo", "Empleo Público", "27/11/2026"),
            False,
        )
        fetched: list[str] = []

        def fake_fetch(request: Request) -> str:
            fetched.append(request.full_url)
            return page1 if len(fetched) == 1 else page2

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Anuncios", "Empleo Público"})
        self.assertEqual([row["fecha_publicacion"] for row in result.anuncios], ["2026-11-17", "2026-11-27"])


if __name__ == "__main__":
    unittest.main()
