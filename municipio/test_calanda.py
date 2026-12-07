from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.calanda import CalandaAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://calanda.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://calanda.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-{doc_id[:4]}</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title} description</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class CalandaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        from municipio.gestiona_board import parse_rows

        html = "<table>" + _row(
            "b9d1c421-1144-41bc-8be3-822eaf54a101",
            "Convocatoria de empleo público",
            "Empleo Público",
            "Selecciones de Personal",
            "26/08/2025",
        ) + "</table>"
        (notice,) = parse_rows(html, BOARD)
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["procedimiento"], "Selecciones de Personal")
        self.assertEqual(notice["fecha_publicacion"], "2025-08-26")
        self.assertEqual(notice["expediente"], "EXP-b9d1")
        self.assertEqual(notice["url"], "https://calanda.sedelectronica.es/preview-document/b9d1c421-1144-41bc-8be3-822eaf54a101")

    def test_reader_follows_multiple_pages_without_category_filter(self):
        page1 = "<table>" + _row(
            "b9d1c421-1144-41bc-8be3-822eaf54a101", "Empleo", "Empleo Público", "Personal", "26/08/2025"
        ) + '''</table><a id="pager" class="more_results" onclick="wicketAjaxGet('/next',null)">Más</a>'''
        page2 = "<table>" + _row(
            "c3a6f123-1144-41bc-8be3-822eaf54a102", "Ordenanza", "Anuncios", "Disposiciones Normativas", "04/11/2026"
        ) + "</table>"
        visited: list[str] = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return page1 if len(visited) == 1 else page2

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual([row["categoria"] for row in result.anuncios], ["Empleo Público", "Anuncios"])
        self.assertEqual(len(visited), 2)
        self.assertIn("/next", visited[1])

    def test_adapter_uses_shared_board_reader(self):
        adapter = CalandaAyuntamientoAdapter("calanda", {}, "https://calanda.sedelectronica.es")
        self.assertEqual(adapter.base_url, "https://calanda.sedelectronica.es")
        self.assertEqual(adapter.read_anuncios.__name__, "read_anuncios")


if __name__ == "__main__":
    unittest.main()
