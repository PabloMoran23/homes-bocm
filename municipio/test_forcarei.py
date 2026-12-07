from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.forcarei import BOARD_URL, ForcareiAyuntamientoAdapter


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://forcarei.sedelectronica.gal/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedemento X</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descrición {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class ForcareiBoardTests(unittest.TestCase):
    def setUp(self):
        self.adapter = ForcareiAyuntamientoAdapter("forcarei")

    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self):
        html = '<table>' + _row(
            "12345678-1234-1234-1234-123456789abc", "Oferta de emprego público", "Emprego Público", "01/07/2026"
        ) + '</table>'
        result = self.adapter.read_anuncios(BOARD_URL, fetch=lambda request: html, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        item = result.anuncios[0]
        self.assertEqual(item["titulo"], "Oferta de emprego público")
        self.assertEqual(item["categoria"], "Emprego Público")
        self.assertEqual(item["fecha_publicacion"], "2026-07-01")
        self.assertTrue(item["url"].startswith("https://forcarei.sedelectronica.gal/preview-document/"))
        self.assertTrue(item["id"].startswith("forcarei-espublico-"))

    def test_follows_multiple_pages_and_deduplicates(self):
        first = '<table>' + _row(
            "12345678-1234-1234-1234-123456789abc", "Aviso do padrón", "Anuncios", "03/05/2026"
        ) + '</table><div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'/more\')">Máis</button></div>'
        second = '<table>' + _row(
            "abcdefab-1234-1234-1234-123456789abc", "Aprobación de ordenanza", "Normativa", "04/05/2026"
        ) + '</table>'
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = self.adapter.read_anuncios(BOARD_URL, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Aviso do padrón", "Aprobación de ordenanza"})


if __name__ == "__main__":
    unittest.main()
