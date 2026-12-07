"""Deterministic parser and pagination tests for Canena's Gestiona board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://canena.sedelectronica.es/board/"


def row(title: str, doc_id: str, date: str, category: str = "") -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_dateFrom">' + date + "</td>"
        '<td class="class_boardCategory">' + category + "</td>"
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class CanenaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = row(
            "Anuncio de aprobación del padrón fiscal",
            "7556cbc8-fed4-4bed-a386-5b9551c802b2",
            "03/12/2026",
            "Hacienda",
        )
        notices = parse_rows(page, BOARD)
        self.assertEqual(len(notices), 1)
        notice = notices[0]
        self.assertEqual(notice["titulo"], "Anuncio de aprobación del padrón fiscal")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notice["categoria"], "Hacienda")
        self.assertEqual(notice["url"], "https://canena.sedelectronica.es/preview-document/7556cbc8-fed4-4bed-a386-5b9551c802b2")
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_reads_all_pages_and_deduplicates_overlapping_rows(self):
        first = (
            '<table><tbody>'
            + row("Anuncio de aprobación del padrón fiscal", "7556cbc8-fed4-4bed-a386-5b9551c802b2", "03/12/2026")
            + '</tbody></table><a class="more_results" href="#" '
            "onclick=\"wicketAjaxGet('/next-page',null,null,null);return false;\">Mostrar más</a>"
        )
        second = (
            '<table><tbody>'
            + row("Convocatoria de empleo público", "68786f14-4fa2-49a2-b4a5-1e08e0b3d16f", "06/12/2026")
            + row("Anuncio de aprobación del padrón fiscal", "7556cbc8-fed4-4bed-a386-5b9551c802b2", "03/12/2026")
            + "</tbody></table>"
        )
        responses = iter((first, second))
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(requested, [BOARD, "https://canena.sedelectronica.es/next-page"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {notice["titulo"] for notice in result.anuncios},
            {"Anuncio de aprobación del padrón fiscal", "Convocatoria de empleo público"},
        )


if __name__ == "__main__":
    unittest.main()
