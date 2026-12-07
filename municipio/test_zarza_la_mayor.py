"""Deterministic tests for the Zarza la Mayor notice capture configuration."""
from __future__ import annotations

import unittest
from urllib.parse import urlparse

from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name">{title}</td>
<td class="class_folderCode">EXP-1</td>
<td class="class_folderName">Procedimiento Genérico</td>
<td class="class_boardCategory">{category}</td>
<td class="class_description">Aviso público</td>
<td class="class_dateFrom">02/12/2026</td>
<a href="/preview-document/{doc_id}">Documento</a></tr>'''


class ZarzaLaMayorBoardTests(unittest.TestCase):
    BOARD = "https://zarzalamayor.sedelectronica.es/board/"

    def test_includes_non_urbanism_notice_and_source_metadata(self):
        html = _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo")
        rows = parse_rows(html, self.BOARD)
        self.assertEqual(len(rows), 1)
        notice = rows[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(notice["expediente"], "EXP-1")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_reads_all_pages_without_filtering(self):
        first = (_row("11111111-1111-4111-8111-111111111111", "Aviso general") +
                 '<a class="more_results" onclick="wicketAjaxGet(\'/page/2\')">Más</a>')
        second = _row("22222222-2222-4222-8222-222222222222", "Aprobación de presupuesto", "Hacienda")
        requested = []

        def fake_fetch(request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(self.BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios],
                         ["Aviso general", "Aprobación de presupuesto"])
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)
        self.assertTrue(all(urlparse(row["url"]).scheme == "https" for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
