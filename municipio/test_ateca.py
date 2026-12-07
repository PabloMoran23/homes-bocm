"""Deterministic tests for Ateca's shared Gestiona notice reader."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://ateca.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-7</td>'
        '<td class="class_folderName">Procedimiento de prueba</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción original</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class AtecaBoardTests(unittest.TestCase):
    def test_keeps_non_urban_planning_notice_and_original_metadata(self):
        row = _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo temporal",
            "Empleo público",
            "07/03/2025",
        )
        from municipio.gestiona_board import parse_rows

        result = parse_rows(row, BOARD)
        self.assertEqual(len(result), 1)
        notice = result[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo temporal")
        self.assertEqual(notice["categoria"], "Empleo público")
        self.assertEqual(notice["procedimiento"], "Procedimiento de prueba")
        self.assertEqual(notice["fecha_publicacion"], "2025-03-07")
        self.assertEqual(notice["expediente"], "EXP-7")
        self.assertEqual(
            notice["url"],
            "https://ateca.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111",
        )

    def test_reads_all_pages_and_deduplicates_by_stable_id(self):
        first = (
            '<table id="AdvertisementBoardListPanel">'
            + _row("11111111-1111-4111-8111-111111111111", "Bando", "Información", "01/02/2025")
            + '</table><a class="more_results" id="pager" '
            "onclick=\"wicketAjaxGet('/next-page')\">Mostrar más</a>"
        )
        second = (
            "<ajax-response><component id=\"table\">"
            + _row("22222222-2222-4222-8222-222222222222", "Bolsa de empleo", "Empleo", "03/02/2025").replace("<", "&lt;").replace(">", "&gt;")
            + "</component><component id=\"pager\">"
            "&lt;div id=\"pager\" style=\"display:none\"&gt;&lt;/div&gt;"
            "</component></ajax-response>"
        )
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(requested[0], BOARD)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)
        self.assertEqual(result.anuncios[1]["categoria"], "Empleo")


if __name__ == "__main__":
    unittest.main()
