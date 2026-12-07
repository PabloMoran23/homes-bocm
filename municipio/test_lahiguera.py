"""Deterministic tests for Lahiguera's Gestiona board configuration/parser."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.lahiguera import LahigueraAyuntamientoAdapter
from municipio.gestiona_board import read_board


def row(doc_id: str, title: str, date: str = "") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Aviso público</td>'
        '<td class="class_boardCategory">General</td>'
        '<td class="class_description">Información municipal</td>'
        + (f'<td class="class_dateFrom">{date}</td>' if date else "")
        + f'<td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'
    )


class LahigueraTests(unittest.TestCase):
    def test_adapter_uses_board_reader_and_preserves_non_urbanism_notice(self):
        expected = object()
        with patch("municipio.adapters.lahiguera.read_board", return_value=expected) as reader:
            actual = LahigueraAyuntamientoAdapter("lahiguera").read_anuncios(
                "https://lahiguera.sedelectronica.es/board/"
            )
        self.assertIs(actual, expected)
        reader.assert_called_once_with("https://lahiguera.sedelectronica.es/board/")

        page = (
            "<table>"
            + row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "ITV vehículos agrícolas", "06/12/2026")
            + "</table>"
        )
        from municipio.gestiona_board import parse_rows
        notice = parse_rows(page, "https://lahiguera.sedelectronica.es/board/")[0]
        self.assertEqual(notice["titulo"], "ITV vehículos agrícolas")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-06")
        self.assertEqual(notice["categoria"], "General")
        self.assertEqual(notice["url"], "https://lahiguera.sedelectronica.es/preview-document/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")

    def test_reader_follows_multiple_pages(self):
        board = "https://lahiguera.sedelectronica.es/board/"
        first = (
            '<table>' + row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "Bando de fiestas")
            + '</table><a class="more_results" href="/next" '
            "onclick=\"wicketAjaxGet('/next', null, null, null);return false;\">Mostrar más</a>"
        )
        second = '<table>' + row("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "Anuncio de empleo") + "</table>"
        seen = []

        def fake_fetch(request):
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(board, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Bando de fiestas", "Anuncio de empleo"])
        self.assertEqual(seen, [board, "https://lahiguera.sedelectronica.es/next"])
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
