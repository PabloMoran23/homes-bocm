"""Deterministic tests for La Carolina's shared Gestiona notice capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://lacarolina.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, published: str, expediente: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">'
        + title + '</a></td><td class="class_folderCode">' + expediente
        + '</td><td class="class_folderName">Procedimiento municipal</td>'
        + '<td class="class_boardCategory">' + category + '</td>'
        + '<td class="class_description">Descripción</td>'
        + '<td class="class_dateFrom">' + published + '</td></tr>'
    )


def _page(row: str, next_url: str | None) -> str:
    more = (
        '<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\''
        + next_url + '\')">Mostrar más</button></div>' if next_url else ""
    )
    return (
        '<table class="AdvertisementBoardListPanel"><tbody>' + row + '</tbody></table>'
        + more
    )


class LaCarolinaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self) -> None:
        page = _page(
            _row("11111111-1111-4111-8111-111111111111", "Bolsa de empleo", "Empleo Público", "04/12/2026", "EXP-1"),
            None,
        )
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["expediente"], "EXP-1")

    def test_reader_follows_pagination_and_unions_rows(self) -> None:
        first = _page(
            _row("11111111-1111-4111-8111-111111111111", "Bolsa de empleo", "Empleo Público", "04/12/2026", "EXP-1"),
            "../?page-token=2",
        )
        second_fragment = _page(
            _row("22222222-2222-4222-8222-222222222222", "Aprobación de plan", "Urbanismo", "03/12/2026", "EXP-2"),
            None,
        )
        second_table = second_fragment.split("<div class=\"more_results\"")[0]
        response_two = "<ajax-response><component id=\"id10\">" + second_table.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") + "</component></ajax-response>"
        responses = [first, response_two]
        requests: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            return responses.pop(0)

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(requests), 2)
        self.assertEqual([row["categoria"] for row in result.anuncios], ["Empleo Público", "Urbanismo"])


if __name__ == "__main__":
    unittest.main()
