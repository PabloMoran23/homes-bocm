"""Deterministic tests for the shared Gestiona reader used by Algarinejo."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://algarinejo.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Certificados o Informes</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Aviso municipal</td>'
        f'<td class="class_dateFrom">{published}</td></tr>'
    )


class AlgarinejoGestionaTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_metadata(self):
        page = _row("11111111-1111-4111-8111-111111111111", "Listado de candidatos a jurado", "Anuncios", "29/10/2026")
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Listado de candidatos a jurado")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["procedimiento"], "Certificados o Informes")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-29")
        self.assertIn("gestiona-", rows[0]["id"])

    def test_reads_more_results_page_and_deduplicates(self):
        first = (
            '<div id="results">'
            + _row("11111111-1111-4111-8111-111111111111", "Aviso general", "Anuncios", "29/10/2026")
            + '</div><a class="more_results" href="#" '
            "onclick=\"wicketAjaxGet('/next-page')\">Mostrar más</a>"
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row("22222222-2222-4222-8222-222222222222", "Edicto padrón", "Hacienda", "30/10/2026")
            + _row("11111111-1111-4111-8111-111111111111", "Aviso general", "Anuncios", "29/10/2026")
            + "]]></component></ajax-response>"
        )
        seen: list[str] = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Aviso general", "Edicto padrón"])
        self.assertEqual(seen, [BOARD, "https://algarinejo.sedelectronica.es/next-page"])


if __name__ == "__main__":
    unittest.main()
