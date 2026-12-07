"""Deterministic tests for Sesma's shared Gestiona notice-board path."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://aytosesma.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://aytosesma.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Descripción de prueba</td>
<td class="class_dateFrom">{date}</td></tr>'''


def _page(row: str, more: str | None = None) -> str:
    button = f'<a class="more_results" onclick="wicketAjaxGet(\'{more}\')">Mostrar más</a>' if more else ""
    return f'<table>{row}</table>{button}'


class SesmaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_category_and_date(self):
        rows = parse_rows(_page(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de pleno", "Anuncios", "01/12/2026")), BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de pleno")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")

    def test_reader_follows_pagination_and_deduplicates(self):
        first = _page(_row("00000000-0000-0000-0000-000000000001", "Bando", "Bandos", "01/12/2026"), "../?x=next")
        second = '<ajax-response>' + _page(_row("00000000-0000-0000-0000-000000000002", "Subvención", "Subvenciones", "02/12/2026")) + '</ajax-response>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Subvenciones")


if __name__ == "__main__":
    unittest.main()
