from __future__ import annotations

import re
import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://rairizdeveiga.sedelectronica.gal/board/"


def _row(doc_id: str, title: str, procedure: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="{BOARD.rstrip('/')}/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Descrición do aviso</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _page(row: str, *, more: bool) -> str:
    button = (
        '<div class="more_results" id="id13"><button '
        'onclick="var wcall=wicketAjaxGet(\'?page-two\');return !wcall;">Máis publicacións</button></div>'
        if more else ""
    )
    return '<table class="AdvertisementBoardListPanel">' + row + "</table>" + button


class GestionaReaderTests(unittest.TestCase):
    def test_extracts_non_urbanism_notice_and_original_metadata(self) -> None:
        row = _row("11111111-1111-4111-8111-111111111111", "Exposición do censo electoral", "Eleccións", "14/11/2026")
        parsed = parse_rows(_page(row, more=False), BOARD)
        self.assertEqual(len(parsed), 1)
        notice = parsed[0]
        self.assertEqual(notice["titulo"], "Exposición do censo electoral")
        self.assertEqual(notice["procedimiento"], "Eleccións")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-14")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_follows_wicket_pagination_and_deduplicates(self) -> None:
        first = _row("11111111-1111-4111-8111-111111111111", "Aviso municipal", "Anuncios", "14/11/2026")
        second = _row("22222222-2222-4222-8222-222222222222", "Exposición do censo", "Eleccións", "15/11/2026")
        pages = {
            BOARD: _page(first, more=True),
            BOARD + "?page-two": _page(second, more=False),
        }
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return pages[request.full_url]

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(calls, [BOARD, BOARD + "?page-two"])


if __name__ == "__main__":
    unittest.main()
