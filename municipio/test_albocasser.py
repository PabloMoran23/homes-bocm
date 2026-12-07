from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://albocasser.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str = "") -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Detalle</td>
    <td class="class_dateFrom">02/12/2026</td></tr>'''


class AlbocasserNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = row("11111111-1111-1111-1111-111111111111", "Bando de fiestas", "Avisos")
        parsed = parse_rows(html, BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Bando de fiestas")
        self.assertEqual(parsed[0]["categoria"], "Avisos")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-02")
        self.assertTrue(parsed[0]["url"].startswith("https://albocasser.sedelectronica.es/preview-document/"))

    def test_reader_follows_pagination_and_keeps_all_subjects(self):
        first = row("11111111-1111-1111-1111-111111111111", "Bando de fiestas") + '''
        <a id="pager" class="more_results" href="#" onclick="wicketAjaxGet('/next-page')">Mostrar más</a>'''
        second = row("22222222-2222-2222-2222-222222222222", "Licitación de obras", "Contratación")
        seen = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(seen), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("Bando de fiestas", [r["titulo"] for r in result.anuncios])
        self.assertIn("Licitación de obras", [r["titulo"] for r in result.anuncios])
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
