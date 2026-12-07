"""Deterministic tests for Busot's shared Gestiona notice capture."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://busot.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="https://busot.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicación municipal</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class BusotGestionaTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        html = _row("11111111-1111-4111-8111-111111111111", "Bases bolsa de empleo", "Empleo", "04/12/2026")
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bases bolsa de empleo")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertIn("/preview-document/11111111-1111-4111-8111-111111111111", rows[0]["url"])

    def test_reader_follows_show_more_and_returns_union(self):
        first = f'''<table class="AdvertisementBoardListPanel">{_row(
            "11111111-1111-4111-8111-111111111111", "Bases bolsa de empleo", "Empleo", "04/12/2026"
        )}</table><div class="more_results" id="id26"><a onclick="wicketAjaxGet('../?page=2')">Mostrar más</a></div>'''
        second = "<ajax-response><component id=\"id11\">" + _row(
            "22222222-2222-4222-8222-222222222222", "Aprobación ordenanza", "Ordenanzas", "03/12/2026"
        ) + "</component></ajax-response>"
        requested = []

        def fake_fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Bases bolsa de empleo", "Aprobación ordenanza"])


if __name__ == "__main__":
    unittest.main()
