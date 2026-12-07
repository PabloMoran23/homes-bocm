"""Deterministic tests for the Formentera del Segura notice configuration."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://formenteradelsegura.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">07/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '"></a></tr>'
    )


class FormenteraDelSeguraBoardTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_with_source_metadata(self):
        doc_id = "ca7f45a3-552b-45a2-8f17-10f718c27105"
        page = _row(doc_id, "Lista definitiva de admitidos", "Anuncios")
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["documento_id"], doc_id)
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-07")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_shared_reader_follows_additional_page(self):
        first_id = "ca7f45a3-552b-45a2-8f17-10f718c27105"
        second_id = "cdf6c7c9-5027-4536-913e-2b40e882fa1e"
        first = (
            '<div class="more_results"><a wicket="x" '
            'onclick="wicketAjaxGet(\'/next-page\')">Más</a></div>'
            + _row(first_id, "Aviso municipal", "Anuncios")
        )
        second = '<ajax-response>' + _row(second_id, "Aviso de empleo", "Empleo") + '</ajax-response>'
        pages = [first, second]

        def fake_fetch(request):
            return pages.pop(0)

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {first_id, second_id})


if __name__ == "__main__":
    unittest.main()
