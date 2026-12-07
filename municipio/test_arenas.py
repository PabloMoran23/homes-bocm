"""Deterministic checks for Arenas' shared Gestiona board configuration."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.arenas import ArenasAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://arenas.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_dateFrom">06/11/2026</td>'
        '<a href="/preview-document/' + doc_id + '">documento</a></tr>'
    )


class ArenasAdapterTests(unittest.TestCase):
    def test_adapter_uses_board_result_contract_and_keeps_non_urbanism(self) -> None:
        adapter = ArenasAyuntamientoAdapter("arenas", config={"request_delay_s": 0})
        rows = [
            {
                "id": "gestiona-test-bando",
                "titulo": "Bando sobre horarios",
                "categoria": "Bandos",
                "url": "https://arenas.sedelectronica.es/preview-document/test",
            }
        ]

        # Exercise the adapter's configured shared-reader delegation without
        # making a network request; the complete pagination path is below.
        from unittest.mock import patch
        from municipio.gestiona_board import BoardResult

        with patch("municipio.adapters.arenas.read_board", return_value=BoardResult(BOARD, rows, 0, False)) as reader:
            result = adapter.read_anuncios(BOARD)
        reader.assert_called_once()
        self.assertEqual(result.board_url, BOARD)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Bandos")

    def test_shared_reader_follows_multiple_pages(self) -> None:
        first = (
            '<table><tbody>' + _row("00000000-0000-0000-0000-000000000001", "Bando local", "Bandos")
            + '</tbody></table><div><a id="pager" class="more_results" '
            'href="javascript:wicketAjaxGet(\'/page-two\')">Mostrar más</a></div>'
        )
        second = (
            '<ajax-response><component id="table"><![CDATA['
            '<table><tbody>' + _row("00000000-0000-0000-0000-000000000002", "Ordenanza")
            + '</tbody></table>'
            ']]></component><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component></ajax-response>'
        )
        seen: list[str] = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("/page-two", seen[1])
        self.assertEqual(result.anuncios[0]["categoria"], "Bandos")


if __name__ == "__main__":
    unittest.main()
