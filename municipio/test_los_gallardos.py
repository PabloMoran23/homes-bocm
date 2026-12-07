"""Deterministic tests for Los Gallardos' official Gestiona notice board."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://sede.losgallardos.es/board/"


def row(title, doc_id, date):
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Detalle</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class LosGallardosBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        first = ('<table class="AdvertisementBoardListPanel">' +
                 row("Anuncio de empleo", "00000000-0000-0000-0000-000000000001", "01/02/2025") +
                 '</table><div id="pager"><a class="more_results" '
                 'onclick="wicketAjaxGet(\'/next\')">Mostrar más</a></div>')
        second = ('<table class="AdvertisementBoardListPanel">' +
                  row("Bando de fiestas", "00000000-0000-0000-0000-000000000002", "03/02/2025") +
                  '</table>')
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios},
                         {"Anuncio de empleo", "Bando de fiestas"})
        self.assertEqual({row["fecha_publicacion"] for row in result.anuncios},
                         {"2025-02-01", "2025-02-03"})
        self.assertTrue(all(row["url"].startswith("https://sede.losgallardos.es/")
                            for row in result.anuncios))

    def test_ids_are_stable_across_reads(self):
        page = ('<table class="AdvertisementBoardListPanel">' +
                row("Anuncio de empleo", "00000000-0000-0000-0000-000000000001", "01/02/2025") +
                '</table>')
        first = read_board(BOARD, fetch=lambda _: page, delay_s=0)
        second = read_board(BOARD, fetch=lambda _: page, delay_s=0)
        self.assertEqual(first.anuncios[0]["id"], second.anuncios[0]["id"])


if __name__ == "__main__":
    unittest.main()
