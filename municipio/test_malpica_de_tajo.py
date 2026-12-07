from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://malpicadetajo.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str, category: str = "Ordenanzas y reglamentos") -> str:
    return f'''<tr><td class="class_name"><a href="https://malpicadetajo.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">{doc_id[:3]}/2026</td><td class="class_folderName">Secretaría General</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Publicación para información pública</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class MalpicaDeTajoGestionaTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_metadata(self):
        html = _row("11111111-1111-4111-8111-111111111111", "Aprobación definitiva de ordenanza fiscal", "16/11/2026")
        [notice] = parse_rows(html, BOARD)
        self.assertIn("gestiona-", notice["id"])
        self.assertEqual(notice["titulo"], "Aprobación definitiva de ordenanza fiscal")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-16")
        self.assertEqual(notice["categoria"], "Ordenanzas y reglamentos")
        self.assertEqual(notice["procedimiento"], "Secretaría General")
        self.assertEqual(notice["expediente"], "111/2026")
        self.assertEqual(notice["url"], "https://malpicadetajo.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_collects_rows_across_ajax_pages(self):
        first = _row("11111111-1111-4111-8111-111111111111", "Ordenanza fiscal", "16/11/2026") + '''
        <a class="more_results" id="pager" href="#" onclick="wicketAjaxGet('/next')">Más</a>'''
        second = _row("22222222-2222-4222-8222-222222222222", "Bolsa de empleo", "20/11/2026", "Empleo Público")
        responses = iter((first, f'<ajax-response><component id="rows"><![CDATA[{second}]]></component></ajax-response>'))
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual([item["titulo"] for item in result.anuncios], ["Ordenanza fiscal", "Bolsa de empleo"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(requested), 2)


if __name__ == "__main__":
    unittest.main()
