"""Deterministic parser coverage for Astudillo's Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.astudillo import AstudilloAyuntamientoAdapter, _DocumentLinks
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://astudillo.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento general</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción original</td>
      <td class="class_dateFrom">06/12/2026</td>
    </tr>'''


def _page(row: str, *, more: bool) -> str:
    button = ('<div id="pager" class="more_results" '
              'onclick="wicketAjaxGet(\'../?pageToken=next\',null,null)">Mostrar más</div>') if more else ""
    return ('<html><table><tbody>' + row + '</tbody></table>' + button + '</html>')


class AstudilloBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = _page(_row("11111111-1111-4111-8111-111111111111", "Acta tribunal selección", "Empleo público"), more=False)
        result = AstudilloAyuntamientoAdapter("astudillo").read_anuncios
        # Exercise the shared parser without network, retaining the source category.
        from municipio.gestiona_board import parse_rows
        records = parse_rows(html, "https://astudillo.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Acta tribunal selección")
        self.assertEqual(records[0]["categoria"], "Empleo público")
        self.assertTrue(callable(result))

    def test_reads_second_page_and_marks_terminal_archive_complete(self):
        first = _page(_row("11111111-1111-4111-8111-111111111111", "Bando", "Avisos"), more=True)
        second = ('<ajax-response><component id="pager"><![CDATA['
                  '<div id="pager" style="display:none"></div>'
                  ']]></component><component id="rows"><![CDATA['
                  + _row("22222222-2222-4222-8222-222222222222", "Tasa gimnasio", "Hacienda")
                  + ']]></component></ajax-response>')
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://astudillo.sedelectronica.es/board/", fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Bando", "Tasa gimnasio"])
        self.assertFalse(result.truncated)

    def test_extracts_published_pdf_attachment(self):
        links = _DocumentLinks()
        links.feed('<a href="/preview/pdf/official-file.pdf">PDF</a>')
        self.assertEqual(links.links, ["/preview/pdf/official-file.pdf"])


if __name__ == "__main__":
    unittest.main()
