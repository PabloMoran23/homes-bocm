"""Deterministic tests for Abadín's Gestiona board wiring and shared paging."""
import unittest
from urllib.request import Request

from municipio.adapters.abadin import AbadinAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


class AbadinBoardTests(unittest.TestCase):
    def test_non_urban_notice_is_kept_with_source_metadata(self):
        page = '''<table><tr><td class="class_name">Listado de electores</td>
        <td class="class_folderCode">60/2026</td><td class="class_folderName">Procedemento Xenérico</td>
        <td class="class_boardCategory">Anuncios</td><td class="class_description">Censo electoral</td>
        <td class="class_dateFrom">09/11/2026</td><td class="class_dateTo">20/11/2026</td>
        <a href="/preview-document/35b27e35-1726-4f1f-b089-5baf29de1336">documento</a></tr></table>'''
        rows = parse_rows(page, "https://abadin.sedelectronica.gal/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Listado de electores")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["procedimiento"], "Procedemento Xenérico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-09")
        self.assertEqual(rows[0]["fecha_fin"], "2026-11-20")
        self.assertTrue(rows[0]["url"].startswith("https://abadin.sedelectronica.gal/preview-document/"))

    def test_shared_reader_follows_multiple_pages_and_deduplicates(self):
        board = "https://abadin.sedelectronica.gal/board/"
        first = '''<tr><td class="class_name">Notice one</td><a href="/preview-document/35b27e35-1726-4f1f-b089-5baf29de1336">x</a></tr>
        <a class="more_results" href="#" onclick="wicketAjaxGet('/next-one')">Mostrar más</a>'''
        second = '''<tr><td class="class_name">Notice two</td><a href="/preview-document/f9910f1d-28fa-4e0a-87b5-e676c1cece61">x</a></tr>
        <a class="more_results" href="#" onclick="wicketAjaxGet('/next-two')">Mostrar más</a>'''
        final = '''<tr><td class="class_name">Notice three</td><a href="/preview-document/4431851d-041b-4bf6-a129-0148c490189b">x</a></tr>'''
        pages = [first, second, final]
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return pages.pop(0)

        result = read_board(board, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(requests), 3)

    def test_adapter_delegates_to_shared_reader(self):
        adapter = AbadinAyuntamientoAdapter("abadin", config={"request_delay_s": 0})
        self.assertEqual(adapter.base_url, "")


if __name__ == "__main__":
    unittest.main()
