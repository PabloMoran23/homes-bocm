"""Deterministic tests for Coreses' shared Gestiona notice board."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://coreses.sedelectronica.es/board/"


def row(doc: str, title: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://coreses.sedelectronica.es/preview-document/{doc}">{title}</a></td>
<td class="class_folderCode">12/2026</td><td class="class_folderName">Procedimiento Genérico</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">Descripción</td>
<td class="class_dateFrom">{date}</td></tr>'''


class CoresesBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_source_metadata(self):
        html = row("11111111-1111-4111-8111-111111111111", "Juez de Paz", "16/11/2026")
        record, = parse_rows(html, BOARD)
        self.assertEqual(record["titulo"], "Juez de Paz")
        self.assertEqual(record["fecha_publicacion"], "2026-11-16")
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["procedimiento"], "Procedimiento Genérico")
        self.assertIn("/preview-document/", record["url"])

    def test_reads_all_pages_and_deduplicates(self):
        one = row("11111111-1111-4111-8111-111111111111", "Bando", "01/11/2026")
        two = row("22222222-2222-4222-8222-222222222222", "Ayuda", "02/11/2026")
        first = one + '''<a class="more_results" href="?page=2" onclick="wicketAjaxGet('/next', null)">Más</a>'''
        pages = [first, two]

        def fetch(_request):
            return pages.pop(0)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _delay: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({a["titulo"] for a in result.anuncios}, {"Bando", "Ayuda"})


if __name__ == "__main__":
    unittest.main()
