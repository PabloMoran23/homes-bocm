"""Contract tests for the Hontanares de Eresma Gestiona board capture."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://hontanaresdeeresma.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://hontanaresdeeresma.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_folderCode">EXP-2026/01</td>
      <td class="class_folderName">Publicación municipal</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">01/12/2026</td>
      <td class="class_endDate">15/12/2026</td>
    </tr>'''


def _more(url: str, element_id: str = "pager") -> str:
    return f'<div id="{element_id}" class="more_results" onclick="wicketAjaxGet(\'{url}\')">Más</div>'


class HontanaresBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_source_metadata(self) -> None:
        page = "<table>" + _row(
            "11111111-1111-4111-8111-111111111111", "CONVOCATORIA DE EMPLEO", "Empleo"
        ) + "</table>"
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "CONVOCATORIA DE EMPLEO")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertEqual(notice["fecha_fin"], "2026-12-15")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_reads_all_pages_and_deduplicates_rows(self) -> None:
        first = "<table>" + _row(
            "11111111-1111-4111-8111-111111111111", "AVISO MUNICIPAL"
        ) + "</table>" + _more("/next-1")
        second = "<table>" + _row(
            "22222222-2222-4222-8222-222222222222", "SUBVENCIÓN MUNICIPAL", "Subvenciones"
        ) + "</table>" + _more("/next-2")
        final = '''<ajax-response><component id="pager"><![CDATA[
          <div id="pager" style="display:none"></div>
        ]]></component></ajax-response>'''
        pages = [first, second, final]
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return pages.pop(0)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "AVISO MUNICIPAL", "SUBVENCIÓN MUNICIPAL"
        ])
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
