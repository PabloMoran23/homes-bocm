"""Deterministic checks for Granja de Rocamora's Gestiona capture setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://granjaderocamora.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Convocatorias</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Aviso público</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


def _page(row: str, next_url: str | None = None) -> str:
    more = (
        '<a class="more_results" onclick="wicketAjaxGet(\'' + next_url + '\')">'
        'Mostrar más</a>' if next_url else ''
    )
    return '<table>' + row + '</table>' + more


class GestionaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self) -> None:
        page = _page(_row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo público", "Empleo", "04/12/2026",
        ))

        def fetch(request: Request) -> str:
            self.assertEqual(request.full_url, BOARD)
            return page

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(notice["expediente"], "EXP-1")

    def test_show_more_pages_are_followed_and_deduplicated(self) -> None:
        page1 = _page(_row(
            "11111111-1111-4111-8111-111111111111", "Bases convocatoria",
            "Anuncios", "04/12/2026",
        ), "/board/page-2")
        page2 = _page(_row(
            "22222222-2222-4222-8222-222222222222", "Aviso de corte de agua",
            "Avisos", "03/12/2026",
        ), "/board/page-3")
        page3 = _page(_row(
            "33333333-3333-4333-8333-333333333333", "Acuerdo municipal",
            "Anuncios", "02/12/2026",
        ))
        responses = {BOARD: page1, "https://granjaderocamora.sedelectronica.es/board/page-2": page2,
                     "https://granjaderocamora.sedelectronica.es/board/page-3": page3}
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return responses[request.full_url]

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(requested, list(responses))
        self.assertEqual(len({notice["id"] for notice in result.anuncios}), 3)


if __name__ == "__main__":
    unittest.main()
