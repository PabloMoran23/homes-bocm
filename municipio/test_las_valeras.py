"""Deterministic parser and pagination checks for the Las Valeras board."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.las_valeras import parse_preview_attachment


BOARD = "https://ayuntamientolasvaleras.sedelectronica.es/board/"


def _row(doc_id: str, title: str, procedure: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">Anuncios</td>
    <td class="class_description">{title}</td>
    <td class="class_dateFrom">06/12/2026</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class LasValerasBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        html = _row(
            "33fbf340-9b48-4ec4-8af8-861a8b153ca9",
            "Relación definitiva de candidatos a jurados",
            "Procedimiento Genérico",
        )
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertIn("jurados", rows[0]["titulo"])
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertTrue(rows[0]["url"].startswith("https://ayuntamientolasvaleras.sedelectronica.es/"))

    def test_reader_visits_next_page_and_deduplicates(self):
        first = _row("11111111-1111-4111-8111-111111111111", "Bando municipal", "Avisos") + '''
        <a class="more_results" href="#" onclick="wicketAjaxGet('/board/more')">Mostrar más</a>'''
        second = _row("22222222-2222-4222-8222-222222222222", "Bolsa de empleo", "Empleo")
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando municipal", "Bolsa de empleo"})
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)

    def test_preview_pdf_is_exposed_as_an_absolute_attachment(self):
        page = '<iframe title="Bando publicado" src="/preview/pdf/document.pdf"></iframe>'
        self.assertEqual(
            parse_preview_attachment(page, "https://ayuntamientolasvaleras.sedelectronica.es/preview-document/id"),
            {
                "titulo": "Bando publicado",
                "url": "https://ayuntamientolasvaleras.sedelectronica.es/preview/pdf/document.pdf",
            },
        )


if __name__ == "__main__":
    unittest.main()
