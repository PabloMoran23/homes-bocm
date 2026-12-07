"""Deterministic contract tests for Noja's Gestiona board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://noja.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, published: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">' + published + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class NojaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata(self):
        html = row(
            "b2f3d9b7-97a3-4f85-91e3-cba1f529c99c",
            "Convocatoria de empleo público",
            "Empleo",
            "06/12/2026",
        )
        notices = parse_rows(html, BOARD)
        self.assertEqual(len(notices), 1)
        notice = notices[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-06")
        self.assertEqual(
            notice["url"],
            "https://noja.sedelectronica.es/preview-document/b2f3d9b7-97a3-4f85-91e3-cba1f529c99c",
        )

    def test_reader_follows_multiple_pages(self):
        first_id = "b2f3d9b7-97a3-4f85-91e3-cba1f529c99c"
        second_id = "aa48a225-03d7-4ab8-a72a-2cb87512574b"
        first = (
            '<table>' + row(first_id, "Bando de tráfico", "Bandos", "01/12/2026")
            + '</table><a class="more_results" href="#" '
            "onclick=\"wicketAjaxGet('/next-page')\">Más</a>"
        )
        second = '<table>' + row(second_id, "Anuncio de subvención", "Anuncios", "02/12/2026") + '</table>'
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Anuncios")
        self.assertEqual(calls, [BOARD, "https://noja.sedelectronica.es/next-page"])


if __name__ == "__main__":
    unittest.main()
