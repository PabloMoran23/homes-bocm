from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.o_irixo import OIrixoAyuntamientoAdapter
from municipio.gestiona_board import parse_rows


BOARD = "https://oirixo.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Procedemento</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_dateFrom">03/12/2026</td>
    <td><a href="/preview-document/{doc_id}">documento</a></td></tr>'''


class OIrixoBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        rows = parse_rows(_row("12345678-1234-1234-1234-123456789abc", "Aprobación de bases de axudas", "Axudas e Subvencións"), BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aprobación de bases de axudas")
        self.assertEqual(rows[0]["categoria"], "Axudas e Subvencións")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(rows[0]["url"], "https://oirixo.sedelectronica.es/preview-document/12345678-1234-1234-1234-123456789abc")

    def test_reads_all_pages_and_deduplicates(self):
        doc1 = "12345678-1234-1234-1234-123456789abc"
        doc2 = "abcdefab-1234-1234-1234-123456789abc"
        page1 = _row(doc1, "First notice") + '''<a class="more_results" href="#" onclick="wicketAjaxGet('/next1')">More</a>'''
        page2 = _row(doc1, "First notice") + _row(doc2, "Second notice", "Emprego")
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return page1 if len(calls) == 1 else page2

        # Exercise pagination behavior against the same reader the adapter
        # delegates to; the live board currently exposes only one page.
        from municipio.gestiona_board import read_board

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r["titulo"] for r in result.anuncios], ["First notice", "Second notice"])

    def test_adapter_is_a_portal_adapter(self):
        adapter = OIrixoAyuntamientoAdapter(slug="o-irixo", base_url="https://irixo.gal/")
        self.assertEqual(adapter.slug, "o-irixo")
        self.assertEqual(adapter._disabled("planning")["status"], "skipped")


if __name__ == "__main__":
    unittest.main()
