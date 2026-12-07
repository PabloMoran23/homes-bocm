"""Deterministic checks for Alfajarín's official Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://alfajarin.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str = "", date: str = "") -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        f'<td class="class_boardCategory">{category}</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class AlfajarinBoardTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_with_source_metadata(self) -> None:
        page = '<table>' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo público",
            "Empleo",
            "03/12/2026",
        ) + "</table>"
        result = read_board(
            BOARD,
            fetch=lambda request: page,
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertTrue(notice["url"].startswith("https://alfajarin.sedelectronica.es/preview-document/"))
        self.assertFalse(result.truncated)

    def test_follows_more_publications_and_collects_both_pages(self) -> None:
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "Bando municipal")
            + '</table><a class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'/board?1-1.ILinkListener-pager-more\')">Más</a>'
        )
        second = '<table>' + _row(
            "22222222-2222-4222-8222-222222222222",
            "Anuncio de aprobación inicial del presupuesto",
            "Hacienda",
        ) + "</table>"
        calls: list[Request] = []

        def fetch(request: Request) -> str:
            calls.append(request)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual([r["titulo"] for r in result.anuncios], [
            "Bando municipal",
            "Anuncio de aprobación inicial del presupuesto",
        ])
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
