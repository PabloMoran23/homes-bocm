"""Deterministic parser and pagination checks for Minglanilla's Gestiona board."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://aytominglanilla.sedelectronica.es/board/"


def _row(title: str, folder: str, document: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">' + folder + '</td>'
        '<td class="class_folderName">General</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Publicación municipal</td>'
        '<td class="class_dateFrom">07/10/2026</td>'
        '<td><a href="/preview-document/' + document + '">Ver</a></td></tr>'
    )


class MinglanillaBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_explicit_metadata(self):
        html = _row("Convocatoria de empleo público", "EXP-7", "00000000-0000-0000-0000-000000000001")
        from municipio.gestiona_board import parse_rows

        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-07")
        self.assertEqual(rows[0]["expediente"], "EXP-7")
        self.assertIn("/preview-document/", rows[0]["url"])

    def test_reads_all_pages_and_deduplicates(self):
        first = (
            '<div id="board"><table>'
            + _row("Convocatoria de empleo público", "EXP-7", "00000000-0000-0000-0000-000000000001")
            + '</table></div><a class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'/next-page\')">Más publicaciones</a>'
        )
        second = (
            '<div id="board"><table>'
            + _row("Aprobación de presupuesto", "EXP-8", "00000000-0000-0000-0000-000000000002")
            + _row("Convocatoria de empleo público", "EXP-7", "00000000-0000-0000-0000-000000000001")
            + '</table></div>'
        )
        pages = {BOARD: first, "https://aytominglanilla.sedelectronica.es/next-page": second}

        def fetch(request: Request) -> str:
            return pages[request.full_url]

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {
            "Convocatoria de empleo público", "Aprobación de presupuesto"
        })


if __name__ == "__main__":
    unittest.main()
