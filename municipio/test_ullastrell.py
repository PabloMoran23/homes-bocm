from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://ullastrell.eadministracio.cat/board/"


def row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procediment municipal</td>
      <td class="class_boardCategory">Anuncis</td>
      <td class="class_description">Descripció de l'avís</td>
      <td class="class_dateFrom">02/12/2026</td>
      <td><a href="{BOARD}preview-document/{doc_id}">Document</a></td></tr>'''


class UllastrellBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        rows = parse_rows(row("11111111-1111-4111-8111-111111111111", "Convocatòria de personal"), BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatòria de personal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["categoria"], "Anuncis")
        self.assertEqual(rows[0]["procedimiento"], "Procediment municipal")
        self.assertEqual(rows[0]["expediente"], "EXP-1")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_reader_follows_additional_page(self):
        first = '<div class="AdvertisementBoardListPanel"><table>' + row(
            "11111111-1111-4111-8111-111111111111", "Bando informatiu"
        ) + '''</table></div><a class="more_results" id="more"
          onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '<ajax-response><component id="table"><![CDATA[' + row(
            "22222222-2222-4222-8222-222222222222", "Convocatòria de personal"
        ) + ']]></component></ajax-response>'
        visited: list[str] = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, [BOARD, "https://ullastrell.eadministracio.cat/next"])


if __name__ == "__main__":
    unittest.main()
