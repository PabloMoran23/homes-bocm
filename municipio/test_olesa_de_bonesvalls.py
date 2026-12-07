"""Deterministic tests for the Olesa Gestiona notice-board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://olesadebonesvalls.eadministracio.cat/board/"


def _row(doc_id: str, title: str, category: str = "General") -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-2026-1</td>
      <td class="class_folderName">Actuació genèrica</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicació municipal</td>
      <td class="class_dateFrom">02/12/2026</td>
    </tr>'''


def _page(row: str, more: str = "") -> str:
    return f'<table class="AdvertisementBoardListPanel"><tbody>{row}</tbody></table>{more}'


class OlesaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        page = _page(_row("00000000-0000-0000-0000-000000000001", "CALENDARI FISCAL 2027", "Hisenda"))
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "CALENDARI FISCAL 2027")
        self.assertEqual(rows[0]["categoria"], "Hisenda")
        self.assertEqual(rows[0]["procedimiento"], "Actuació genèrica")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["url"], "https://olesadebonesvalls.eadministracio.cat/preview-document/00000000-0000-0000-0000-000000000001")

    def test_reader_follows_show_more_and_deduplicates(self):
        first_id = "00000000-0000-0000-0000-000000000001"
        second_id = "00000000-0000-0000-0000-000000000002"
        first = _page(_row(first_id, "CALENDARI FISCAL 2027"),
                      '<a class="more_results" id="pager" onclick="wicketAjaxGet(\'/next-page\')">more</a>')
        second = _page(_row(first_id, "CALENDARI FISCAL 2027") + _row(second_id, "CONVOCATÒRIA PLE ORDINARI"))
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else '<ajax-response><component id="pager"><![CDATA[' + second + ']]></component></ajax-response>'

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"CALENDARI FISCAL 2027", "CONVOCATÒRIA PLE ORDINARI"})
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
