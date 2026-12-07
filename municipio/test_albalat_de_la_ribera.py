"""Regression checks for the Albalat municipal Gestiona notice board."""
from __future__ import annotations

import urllib.request
import unittest

from municipio.gestiona_board import read_board


BOARD = "https://albalatdelaribera.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str = "01/12/2026") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="https://albalatdelaribera.sedelectronica.es/preview-document/'
        + doc_id + '">document</a></td></tr>'
    )


class AlbalatBoardTests(unittest.TestCase):
  def test_read_board_keeps_non_urbanism_notice_and_follows_more_pages(self):
    first = (
        '<html><body><table class="board">'
        + _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo público")
        + '</table><a class="more_results" href="#" '
        'onclick="wicketAjaxGet(\'/board?1-1.ILinkListener-board-more\'); return false;">'
        'Mostrar más</a></body></html>'
    )
    second = (
        '<table class="board">'
        + _row("22222222-2222-4222-8222-222222222222", "Calendario fiscal municipal")
        + '</table>'
    )
    responses = [first, second]
    requests: list[urllib.request.Request] = []

    def fetch(request: urllib.request.Request) -> str:
        requests.append(request)
        return responses.pop(0)

    result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)

    self.assertEqual(result.clicks, 1)
    self.assertFalse(result.truncated)
    self.assertEqual(len(requests), 2)
    self.assertEqual([row["titulo"] for row in result.anuncios], [
        "Convocatoria de empleo público",
        "Calendario fiscal municipal",
    ])
    self.assertEqual(len({row["id"] for row in result.anuncios}), 2)
