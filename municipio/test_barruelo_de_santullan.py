"""Deterministic tests for the Barruelo municipal notice board parser."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD_URL = "https://barruelodesantullan.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Publicación municipal</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class BarrueloNoticeTests(unittest.TestCase):
    def test_parse_non_urbanism_notice_preserves_source_fields(self):
        html = row(
            "1b490f3f-b69a-48c9-a033-209db55625a3",
            "Convocatoria de empleo público",
            "Empleo",
            "06/12/2026",
        )
        [notice] = parse_rows(html, BOARD_URL)
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-06")
        self.assertEqual(notice["expediente"], "EXP-1")
        self.assertEqual(
            notice["url"],
            "https://barruelodesantullan.sedelectronica.es/preview-document/1b490f3f-b69a-48c9-a033-209db55625a3",
        )

    def test_reads_all_pages_and_deduplicates_rows(self):
        more = "<a class=\"more_results\" onclick=\"wicketAjaxGet('/next-page')\">Mostrar más</a>"
        first = '<table>' + row("00000000-0000-0000-0000-000000000001", "Bando de agua", "Bandos", "01/12/2026") + '</table>' + more
        second = '<table>' + row("00000000-0000-0000-0000-000000000002", "Oferta de empleo", "Empleo", "02/12/2026") + '</table>'
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD_URL, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("/next-page", calls[1])
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Bandos", "Empleo"})


if __name__ == "__main__":
    unittest.main()
