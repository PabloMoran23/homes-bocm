"""Deterministic tests for Argés's shared Gestiona notice-board capture."""

from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.arges import attachment_urls


BOARD = "https://arges.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/'
        f'{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">Test/2026</td>'
        '<td class="class_folderName">Procedimiento municipal</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_dateFrom">07/12/2026</td></tr>'
    )


class ArgesBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_metadata(self) -> None:
        rows = parse_rows(
            _row(
                "00000000-0000-4000-8000-000000000001",
                "Bases bolsa de empleo",
                "Empleo Público",
            ),
            BOARD,
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bases bolsa de empleo")
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento municipal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-07")
        self.assertTrue(rows[0]["url"].startswith("https://arges.sedelectronica.es/"))

    def test_extracts_absolute_pdf_attachment_link(self) -> None:
        urls = attachment_urls(
            '<iframe src="/preview/pdf/secure-copy.pdf"></iframe>',
            "https://arges.sedelectronica.es/preview-document/example",
        )
        self.assertEqual(
            urls,
            ["https://arges.sedelectronica.es/preview/pdf/secure-copy.pdf"],
        )

    def test_reads_multiple_pages_and_deduplicates_rows(self) -> None:
        next_page = "https://arges.sedelectronica.es/board/?wicket=more"
        first = (
            _row("00000000-0000-4000-8000-000000000001", "Bases bolsa", "Empleo Público")
            + '<a id="pager" class="more_results" '
            'href="#" onclick="wicketAjaxGet(\'/board/?wicket=more\')">Mostrar más</a>'
        )
        second = (
            '<ajax-response><component id="results"><![CDATA['
            + _row("00000000-0000-4000-8000-000000000002", "Ordenanza fiscal", "Anuncios")
            + _row("00000000-0000-4000-8000-000000000001", "Bases bolsa", "Empleo Público")
            + ']]></component></ajax-response>'
        )
        requests: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(requests, [BOARD, next_page])
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(
            {row["titulo"] for row in result.anuncios},
            {"Bases bolsa", "Ordenanza fiscal"},
        )


if __name__ == "__main__":
    unittest.main()
