from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://montesquiu.eadministracio.cat/board/"


def row(doc: str, title: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://montesquiu.eadministracio.cat/preview-document/{doc}">{title}</a></td>
    <td class="class_folderCode">12/2026</td><td class="class_folderName">Contractació</td>
    <td class="class_boardCategory">Licitacions</td><td class="class_description">Detall públic</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class MontesquiuBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = row("11111111-1111-4111-8111-111111111111", "Licitació del servei de manteniment", "03/12/2026")
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Licitació del servei de manteniment")
        self.assertEqual(records[0]["categoria"], "Licitacions")
        self.assertEqual(records[0]["procedimiento"], "Contractació")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-03")
        self.assertTrue(records[0]["url"].startswith("https://"))

    def test_reads_more_than_one_page_and_returns_union(self):
        first = '<table class="AdvertisementBoardListPanel">' + row("11111111-1111-4111-8111-111111111111", "Licitació", "03/12/2026") + '</table><a class="more_results" onclick="wicketAjaxGet(\'?page=2\')">Más</a>'
        second = '<table class="AdvertisementBoardListPanel">' + row("22222222-2222-4222-8222-222222222222", "Bando", "02/12/2026") + '</table>'
        pages = [first, second]

        def fetch(request: Request) -> str:
            return pages.pop(0)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertNotEqual(result.anuncios[0]["id"], result.anuncios[1]["id"])


if __name__ == "__main__":
    unittest.main()
