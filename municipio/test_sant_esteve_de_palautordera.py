from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://santestevedepalautordera.eadministracio.cat/board"


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procediment</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripció</td>
    <td class="class_dateFrom">04/12/2026</td></tr>'''


class SantEsteveBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_follows_more_results(self) -> None:
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("11111111-1111-4111-8111-111111111111", "Convocatòria de ple", "Anuncis")
            + '</table><div class="more_results" id="pager">'
            + "<a onclick=\"wicketAjaxGet('?x=next-page')\">Mostrar més</a></div>"
        )
        second = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("22222222-2222-4222-8222-222222222222", "Aprovació inicial del POUM", "Urbanisme")
            + "</table>"
        )
        calls: list[str] = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        non_urbanism = next(x for x in result.anuncios if x["categoria"] == "Anuncis")
        self.assertEqual(non_urbanism["titulo"], "Convocatòria de ple")
        self.assertEqual(non_urbanism["fecha_publicacion"], "2026-12-04")
        self.assertTrue(non_urbanism["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
