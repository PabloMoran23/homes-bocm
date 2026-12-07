"""Deterministic tests for Tous announcement row parsing and shared paging."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://sede.test/preview-document/{doc_id}">{title}</a></td>
    <td class="class_dateFrom">{date}</td><td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Procedimiento</td><td class="class_boardCategory">Anuncios</td>
    <td class="class_description">Aviso público</td></tr>'''


class TousBoardTests(unittest.TestCase):
    board = "https://sede.test/board/"

    def test_non_urbanism_notice_preserves_catalog_metadata(self):
        page = _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "04/03/2026")
        rows = parse_rows(page, self.board)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Convocatoria de empleo")
        self.assertEqual(row["fecha_publicacion"], "2026-03-04")
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["procedimiento"], "Procedimiento")
        self.assertEqual(row["expediente"], "EXP-1")
        self.assertEqual(row["descripcion"], "Aviso público")
        self.assertEqual(row["url"], "https://sede.test/preview-document/00000000-0000-0000-0000-000000000001")

    def test_reader_visits_multiple_pages_and_deduplicates(self):
        first = (
            '<div class="more_results"><a onclick="wicketAjaxGet(\'../?page=2\')">Más</a></div>'
            + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "04/03/2026")
        )
        second = (
            '<ajax-response>'
            + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "04/03/2026")
            + _row("00000000-0000-0000-0000-000000000002", "Ayuda de libros", "05/03/2026")
            + '</ajax-response>'
        )
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(self.board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Convocatoria de empleo", "Ayuda de libros"})


if __name__ == "__main__":
    unittest.main()
