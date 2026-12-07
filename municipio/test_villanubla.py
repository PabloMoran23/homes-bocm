"""Deterministic tests for Villanubla's shared Gestiona notice capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://villanubla.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr class="odd"><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">42/2026</td>'
        '<td class="class_folderName">Selecciones de Personal</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Aviso publicado</td>'
        '<td class="class_dateFrom">01/12/2026</td></tr>'
    )


def _page(row: str, more_url: str | None = None) -> str:
    button = (
        f'<a id="pager" class="more_results" href="#" onclick="wicketAjaxGet(\'{more_url}\');">Más</a>'
        if more_url else ""
    )
    return f"<table>{row}</table>{button}"


class VillanublaGestionaTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = _page(_row("11111111-1111-4111-8111-111111111111", "Resolución de selección", "Empleo Público"))
        result = parse_rows(page, BOARD)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["categoria"], "Empleo Público")
        self.assertEqual(result[0]["procedimiento"], "Selecciones de Personal")
        self.assertEqual(result[0]["fecha_publicacion"], "2026-12-01")

    def test_shared_reader_visits_all_pages_and_deduplicates(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = _page(_row(first_id, "Primero", "Anuncios"), "/board/page-two")
        second = (
            '<ajax-response><component id="results"><![CDATA['
            + _row(first_id, "Primero", "Anuncios")
            + _row(second_id, "Segundo", "Empleo Público")
            + ']]></component><component id="pager"><![CDATA['
            + '<div id="pager" style="display:none"></div>'
            + ']]></component></ajax-response>'
        )
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["categoria"], "Empleo Público")


if __name__ == "__main__":
    unittest.main()
