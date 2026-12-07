from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{doc_id}">ver</a></td>
    <td class="class_boardCategory">{category}</td></tr>'''


class DosbarriosBoardTests(unittest.TestCase):
    def test_captures_non_urbanism_notice(self):
        page = row("11111111-1111-4111-8111-111111111111", "Anuncio de cobranza IAE")
        from municipio.gestiona_board import parse_rows

        records = parse_rows(page, "https://dosbarrios.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertTrue(records[0]["titulo"].startswith("Anuncio de cobranza IAE"))

    def test_reads_all_pages(self):
        first = row("11111111-1111-4111-8111-111111111111", "Anuncio de cobranza") + '''
          <a class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = row("22222222-2222-4222-8222-222222222222", "Convocatoria de empleo")
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://dosbarrios.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
