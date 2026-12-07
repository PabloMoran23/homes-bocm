import html
import unittest
from urllib.parse import urlparse

from municipio.gestiona_board import read_board


def row(title, doc_id, category=""):
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento municipal</td>'
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class AlgarBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        board = "https://ayuntamientodealgar.sedelectronica.es/board/"
        first = (
            '<table id="AdvertisementBoardListPanel"><tbody>'
            + row("Aprobación de padrón municipal", "11111111-1111-1111-1111-111111111111", "Hacienda")
            + "</tbody></table><a class=\"more_results\" href=\"javascript:wicketAjaxGet('/next')\">Mostrar más</a>"
        )
        second = (
            '<table><tbody>'
            + row("Aprobación inicial del planeamiento", "22222222-2222-2222-2222-222222222222", "Urbanismo")
            + "</tbody></table>"
        )
        calls = []

        def fetch(request):
            calls.append(urlparse(request.full_url).path)
            if len(calls) == 1:
                return first
            return '<ajax-response><component id="rows">' + html.escape(second) + "</component></ajax-response>"

        result = read_board(board, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r["titulo"] for r in result.anuncios], [
            "Aprobación de padrón municipal", "Aprobación inicial del planeamiento"
        ])
        self.assertEqual(result.anuncios[0]["categoria"], "Hacienda")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")


if __name__ == "__main__":
    unittest.main()
