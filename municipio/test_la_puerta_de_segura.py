"""Deterministic tests for La Puerta de Segura's Gestiona capture setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://lapuertadesegura.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-' + doc_id[:4] + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">01/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '">Documento</a></tr>'
    )


class GestionaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = row("11111111-1111-4111-8111-111111111111", "Bando de cobranza", "Hacienda")
        notice = parse_rows(page, BOARD)[0]
        self.assertEqual(notice["titulo"], "Bando de cobranza")
        self.assertEqual(notice["categoria"], "Hacienda")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertTrue(notice["url"].startswith("https://lapuertadesegura.sedelectronica.es/"))

    def test_reads_all_rows_across_show_more_page(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table><tbody>' + row(first_id, "Bando de cobranza", "Hacienda") + '</tbody></table>'
            '<a class="more_results" onclick="wicketAjaxGet(\'/more\')">Mostrar más</a>'
        )
        second = '<table><tbody>' + row(second_id, "Convocatoria de empleo", "Personal") + '</tbody></table>'
        requested = []

        def fake_fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Convocatoria de empleo")


if __name__ == "__main__":
    unittest.main()
