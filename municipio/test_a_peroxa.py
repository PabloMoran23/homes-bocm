"""Deterministic tests for the A Peroxa Gestiona board capture contract."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://aperoxa.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str = "01/12/2026", category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">654/2026</td><td class="class_folderName">Acceso á Información Pública</td>
      <td class="class_boardCategory">{category}</td><td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td></tr>'''


class APeroxaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = '<table>' + row(
            "1cc6bec6-db8a-4cab-b6cf-f0636a12c534", "Edicto A PEROXA.3129.126"
        ) + '</table>'
        parsed = parse_rows(page, BOARD)
        self.assertEqual(len(parsed), 1)
        item = parsed[0]
        self.assertEqual(item["titulo"], "Edicto A PEROXA.3129.126")
        self.assertEqual(item["categoria"], "Anuncios")
        self.assertEqual(item["procedimiento"], "Acceso á Información Pública")
        self.assertEqual(item["expediente"], "654/2026")
        self.assertEqual(item["fecha_publicacion"], "2026-12-01")
        self.assertEqual(item["url"], "https://aperoxa.sedelectronica.es/preview-document/1cc6bec6-db8a-4cab-b6cf-f0636a12c534")

    def test_reads_all_pages_and_deduplicates_rows(self):
        first = '<table>' + row("11111111-1111-4111-8111-111111111111", "Aviso general") + '</table>'
        first += '<div id="pager"><a class="more_results" onclick="wicketAjaxGet(\'/next\')">Más</a></div>'
        second = ('<ajax-response><component id="pager">'
                  '&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
                  '</component><table>'
                  + row("22222222-2222-4222-8222-222222222222", "Bases de emprego", "02/12/2026")
                  + '</table></ajax-response>')
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso general", "Bases de emprego"])
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-02")


if __name__ == "__main__":
    unittest.main()
