"""Deterministic tests for Nívar's Gestiona board configuration."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.nivar import NivarAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://ayuntamientodenivar.sedelectronica.es/board/"


def row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">Edictos</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class NivarBoardTests(unittest.TestCase):
    def test_adapter_uses_shared_board_reader(self) -> None:
        expected = object()
        with patch("municipio.adapters.nivar.read_board", return_value=expected) as reader:
            adapter = NivarAyuntamientoAdapter("nivar", config={"request_delay_s": 0})
            self.assertIs(adapter.read_anuncios(BOARD), expected)
            reader.assert_called_once_with(BOARD, insecure_ssl=False, delay_s=0.4)

    def test_shared_reader_collects_notices_across_pages(self) -> None:
        first = (
            '<table><tbody>' + row("00000000-0000-0000-0000-000000000001", "Bando de fiestas")
            + '</tbody></table><a id="pager" class="more_results" '
            "onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>"
        )
        second = '<table><tbody>' + row("00000000-0000-0000-0000-000000000002", "Padrón de agua") + '</tbody></table>'
        pages = iter([first, second])
        result = read_board(BOARD, delay_s=0, fetch=lambda request: next(pages), sleep=lambda _: None)
        self.assertEqual(["Bando de fiestas", "Padrón de agua"], [r["titulo"] for r in result.anuncios])
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
