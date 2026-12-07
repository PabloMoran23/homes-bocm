"""Regression tests for the official Daimús Gestiona board capture."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


def _row(title: str, doc_id: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_description">Aviso de prueba</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


def _page(title: str, doc_id: str, more_url: str | None = None) -> str:
    html = '<table><tbody>' + _row(title, doc_id) + '</tbody></table>'
    if more_url:
        html += (
            '<div class="more_results"><button onclick="wicketAjaxGet(\''
            + more_url + '\',null,null)"></button></div>'
        )
    return html


class DaimusBoardTests(unittest.TestCase):
    def test_non_urban_notice_and_wicket_pagination(self) -> None:
        board = "https://ajuntamentdaimus.sedelectronica.es/board/"
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        pages = [
            _page("Bases de becas escolares", first_id, "?page=next"),
            _page("Aprobación de padrón fiscal", second_id),
        ]
        requested: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return pages[len(requested) - 1]

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Bases de becas escolares", "Aprobación de padrón fiscal",
        ])
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)
        self.assertTrue(all(row["id"].startswith("gestiona-") for row in result.anuncios))

    def test_intermediate_fetch_failure_keeps_rows_and_marks_truncated(self) -> None:
        board = "https://ajuntamentdaimus.sedelectronica.es/board/"
        first_id = "33333333-3333-4333-8333-333333333333"
        requested: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            if len(requested) == 1:
                return _page("Aviso de corte de agua", first_id, "?page=next")
            raise OSError("temporary pagination failure")

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 0)
        self.assertTrue(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Aviso de corte de agua"])


if __name__ == "__main__":
    unittest.main()
