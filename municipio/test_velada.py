"""Deterministic tests for Velada's shared Gestiona notice capture."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://velada.sedelectronica.es/board/"


def _row(doc_id: str, title: str, description: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento municipal</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom"><span>04/12/2026</span></td>
    </tr>'''


class VeladaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_fields(self):
        page = '<table>' + _row(
            "00000000-0000-0000-0000-000000000001",
            "Convocatoria de empleo público",
            "Selección de personal municipal",
        ) + "</table>"
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento municipal")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(rows[0]["url"].startswith("https://velada.sedelectronica.es/preview-document/"))

    def test_reads_all_pages_from_gestiona_more_results(self):
        first = (
            '<table>'
            + _row("00000000-0000-0000-0000-000000000001", "Convocatoria", "Empleo")
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'/next\',null)">Más</a>'
        )
        second = (
            '<ajax-response>'
            + _row("00000000-0000-0000-0000-000000000002", "Ordenanza", "Aprobación inicial")
            + "</ajax-response>"
        )
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Convocatoria", "Ordenanza"])


if __name__ == "__main__":
    unittest.main()
