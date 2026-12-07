"""Deterministic contract tests for Otívar's municipal board adapter."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.otivar import OtivarAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title +
        '</td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class OtivarAdapterTests(unittest.TestCase):
    def test_adapter_delegates_to_shared_gestiona_reader(self) -> None:
        adapter = OtivarAyuntamientoAdapter("otivar", {}, "https://otivar.sedelectronica.es")
        expected = object()
        with patch("municipio.adapters.otivar.read_board", return_value=expected) as reader:
            self.assertIs(adapter.read_anuncios("https://otivar.sedelectronica.es/board/"), expected)
            reader.assert_called_once_with("https://otivar.sedelectronica.es/board/")

    def test_multiple_pages_preserve_non_urbanism_notices(self) -> None:
        board = "https://otivar.sedelectronica.es/board/"
        first = (
            '<table id="results"><tbody>' + _row("11111111-1111-4111-8111-111111111111", "Bando") +
            '</tbody></table><a class="more_results" id="pager" '
            'href="#" onclick="wicketAjaxGet(\'/next-1\')">Mostrar más</a>'
        )
        second = (
            '<table><tbody>' + _row("22222222-2222-4222-8222-222222222222", "Lista de electores") +
            '</tbody></table><a class="more_results" id="pager2" '
            'href="#" onclick="wicketAjaxGet(\'/next-2\')">Mostrar más</a>'
        )
        responses = iter((first, second))
        result = read_board(board, max_clicks=1, delay_s=0, fetch=lambda request: next(responses), sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando", "Lista de electores"})
        self.assertTrue(result.truncated)  # The test deliberately caps after page two.
        self.assertEqual(result.clicks, 1)


if __name__ == "__main__":
    unittest.main()
