"""Deterministic regression checks for Pantoja's shared Gestiona reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.adapters.pantoja import _read_board_resilient


BOARD = "https://pantoja.sedelectronica.es/board/"


def _row(document_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/'
        f'{document_id}">{title}</a></td>'
        '<td class="class_folderCode">AV/1</td>'
        '<td class="class_folderName">Avisos</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Aviso municipal</td>'
        '<td class="class_dateFrom">02/12/2026</td></tr>'
    )


class PantojaBoardPaginationTests(unittest.TestCase):
    def test_paginates_and_keeps_non_urbanism_notices(self) -> None:
        first = (
            '<table>'
            + _row("11111111-1111-4111-8111-111111111111", "Aviso de corte de agua")
            + '</table><div class="more_results"><a '
            'onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a></div>'
        )
        second = (
            '<table>'
            + _row("22222222-2222-4222-8222-222222222222", "Aprobación de planeamiento")
            + "</table>"
        )
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if request.full_url == BOARD else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(
            [row["titulo"] for row in result.anuncios],
            ["Aviso de corte de agua", "Aprobación de planeamiento"],
        )
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")

    def test_intermediate_failure_returns_partial_notices_as_truncated(self) -> None:
        first = (
            '<table>'
            + _row("11111111-1111-4111-8111-111111111111", "Aviso de corte de agua")
            + '</table><div class="more_results"><a '
            'onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a></div>'
        )
        calls = 0

        def fetch(request: Request) -> str:
            nonlocal calls
            calls += 1
            if calls == 1:
                return first
            raise RuntimeError("simulated intermediate page failure")

        result = _read_board_resilient(BOARD, fetch=fetch)

        self.assertEqual(calls, 2)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Aviso de corte de agua")
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
