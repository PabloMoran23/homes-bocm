"""Deterministic contract tests for Santa Cruz de Bezana's board adapter."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.santa_cruz_de_bezana import SantaCruzDeBezanaAdapter
from municipio.gestiona_board import BoardResult, read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''
    <tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción</td>
    <td class="class_dateFrom">07/12/2026</td></tr>
    '''


def _more(url: str, component_id: str = "pager") -> str:
    return f'''<div class="more_results" id="{component_id}">
    <button onclick="wicketAjaxGet('{url}',null,null)">Mostrar más</button></div>'''


class SantaCruzDeBezanaAdapterTests(unittest.TestCase):
    def test_adapter_uses_shared_board_reader_and_keeps_non_urban_notice(self):
        expected = BoardResult("https://example.test/board/", [], 0, False)
        with patch(
            "municipio.adapters.santa_cruz_de_bezana.read_board",
            return_value=expected,
        ) as read:
            adapter = SantaCruzDeBezanaAdapter("santa-cruz-de-bezana")
            result = adapter.read_anuncios("https://example.test/board/")
        read.assert_called_once()
        self.assertIs(result, expected)

        # The shared parser retains original categories for non-planning items.
        page = "<table><tbody>" + _row(
            "00000000-0000-0000-0000-000000000001",
            "Bases de ayuda municipal",
            "Ayudas y Subvenciones",
        ) + "</tbody></table>"
        from municipio.gestiona_board import parse_rows

        row = parse_rows(page, "https://aytobezana.sedelectronica.es/board/")[0]
        self.assertEqual(row["categoria"], "Ayudas y Subvenciones")
        self.assertEqual(row["fecha_publicacion"], "2026-12-07")

    def test_shared_reader_follows_pagination_until_board_end(self):
        board = "https://aytobezana.sedelectronica.es/board/"
        first = (
            "<table><tbody>"
            + _row(
                "00000000-0000-0000-0000-000000000001",
                "Bando municipal",
                "Bandos",
            )
            + "</tbody></table>"
            + _more("../?page-token=2")
        )
        second = (
            "<table><tbody>"
            + _row(
                "00000000-0000-0000-0000-000000000002",
                "Anuncio de subvención",
                "Ayudas y Subvenciones",
            )
            + "</tbody></table>"
        )
        final_xml = (
            '<ajax-response><component id="results"><![CDATA['
            + second
            + ']]></component><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            "]]></component></ajax-response>"
        )
        responses = iter([first, final_xml])
        requests = []

        def fake_fetch(request):
            requests.append(request)
            return next(responses)

        result = read_board(board, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(requests), 2)
        self.assertEqual(
            {row["categoria"] for row in result.anuncios},
            {"Bandos", "Ayudas y Subvenciones"},
        )


if __name__ == "__main__":
    unittest.main()
