"""Deterministic contract tests for Lecrín's Gestiona announcement board."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD_URL = "https://lecrin.sedelectronica.es/board/"


def row(doc_id: str, title: str, procedure: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://lecrin.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicación municipal</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class LecrinBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = row(
            "64ac9e8c-9522-4c24-a44e-f4b882977acd",
            "CENSO ELECTORAL",
            "Padrón Municipal de Habitantes",
            "Anuncios",
            "05/11/2026",
        )
        records = parse_rows(page, BOARD_URL)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["procedimiento"], "Padrón Municipal de Habitantes")
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["fecha_publicacion"], "2026-11-05")
        self.assertEqual(
            record["url"],
            "https://lecrin.sedelectronica.es/preview-document/64ac9e8c-9522-4c24-a44e-f4b882977acd",
        )

    def test_reader_follows_wicket_pagination(self):
        first_id = "64ac9e8c-9522-4c24-a44e-f4b882977acd"
        second_id = "d59ae40a-bf4a-4996-81f3-1ab6221fe438"
        first_page = (
            row(first_id, "Censo", "Padrón", "Anuncios", "05/11/2026")
            + """<a class="more_results" onclick="wicketAjaxGet('/next',null);">Más</a>"""
        )
        next_page = (
            "<ajax-response><component id=\"id12\"><![CDATA["
            + row(second_id, "Bando", "Elecciones", "Bandos", "22/09/2026")
            + "]]></component></ajax-response>"
        )
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first_page if len(calls) == 1 else next_page

        result = read_board(BOARD_URL, fetch=fake_fetch, sleep=lambda _delay: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn(second_id, {item["documento_id"] for item in result.anuncios})
        self.assertEqual(calls, [BOARD_URL, "https://lecrin.sedelectronica.es/next"])


if __name__ == "__main__":
    unittest.main()
