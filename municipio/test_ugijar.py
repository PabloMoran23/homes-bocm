"""Deterministic tests for Ugíjar's official Gestiona board capture."""
import unittest
from urllib.request import Request

from municipio.adapters.ugijar import UgijarAyuntamientoAdapter
from municipio.gestiona_board import read_board

BOARD = "https://ugijar.sedelectronica.es/board/"


def row(title, doc_id, category="Anuncios"):
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{doc_id}"></a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción</td><td class="class_dateFrom">02/12/2026</td></tr>'''


class UgijarBoardTests(unittest.TestCase):
    def test_non_urban_notice_is_kept_with_source_metadata(self):
        page = row("Aprobación de padrón fiscal", "11111111-1111-4111-8111-111111111111", "Anuncios")
        records = __import__("municipio.gestiona_board", fromlist=["parse_rows"]).parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Aprobación de padrón fiscal")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["expediente"], "EXP-1")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-02")
        self.assertTrue(records[0]["url"].startswith("https://ugijar.sedelectronica.es/preview-document/"))

    def test_reader_follows_next_page_and_returns_union(self):
        first = '<table>' + row("Padrón fiscal", "11111111-1111-4111-8111-111111111111") + '</table>' + '''
          <a class="more_results" href="#" onclick="wicketAjaxGet('/next-page')">Mostrar más</a>'''
        second = '<table>' + row("Bases de empleo", "22222222-2222-4222-8222-222222222222", "Empleo") + '</table>'
        seen = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Bases de empleo")
        self.assertIn("/next-page", seen[1])

    def test_adapter_uses_shared_reader(self):
        adapter = UgijarAyuntamientoAdapter("ugijar", {"request_delay_s": 0}, BOARD)
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
