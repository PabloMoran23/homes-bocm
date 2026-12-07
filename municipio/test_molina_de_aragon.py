"""Deterministic contract tests for Molina's Gestiona board configuration."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://molina-aragon.sedelectronica.es/board"


def row(doc: str, title: str, description: str) -> str:
    return f'''<tr><td class="class_name"><a href="{BOARD.replace('/board', '')}/preview-document/{doc}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Padrón de habitantes</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">{description}</td></tr>'''


def page(record: str, more: str | None = None) -> str:
    button = f'<a class="more_results" href="#" onclick="wicketAjaxGet(\'{more}\')">Más</a>' if more else ""
    return f'<table class="AdvertisementBoardListPanel">{record}</table>{button}'


class MolinaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_catalog_metadata(self):
        html = page(row("11111111-1111-4111-8111-111111111111", "EDICTO PADRÓN", "Exposición pública del padrón"))
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "EDICTO PADRÓN")
        self.assertEqual(records[0]["procedimiento"], "Padrón de habitantes")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertTrue(records[0]["id"].startswith("gestiona-"))

    def test_reader_follows_additional_page_and_marks_click_cap(self):
        first = page(row("11111111-1111-4111-8111-111111111111", "EDICTO PADRÓN", "Padrón"), "?ajax=page2")
        second = page(row("22222222-2222-4222-8222-222222222222", "BANDO", "Aviso municipal"), "?ajax=page3")
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, max_clicks=1, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertTrue(result.truncated)
        self.assertEqual(len(requests), 2)


if __name__ == "__main__":
    unittest.main()
