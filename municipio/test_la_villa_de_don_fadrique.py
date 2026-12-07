from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc: str, title: str, category: str) -> str:
    return (f'<tr><td class="class_name">{title}</td>'
            f'<td class="class_folderCode">{doc}</td>'
            f'<td class="class_boardCategory">{category}</td>'
            f'<td><a href="/preview-document/{doc}">documento</a></td></tr>')


def _page(row: str, more: bool) -> str:
    button = '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next\')">Más</a>' if more else ''
    return f'<div class="board"><table>{row}</table>{button}</div>'


class LaVillaDeDonFadriqueBoardTest(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_reads_next_page(self):
        responses = [_page(_row("1/2026", "Bando de corte de agua", "Bandos"), True),
                     _page(_row("2/2026", "Aprobación de ordenanza", "Normativa"), False)]
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return responses.pop(0)

        result = read_board("https://villadonfadrique.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Bandos")
        self.assertIn("Bando de corte de agua", {a["titulo"] for a in result.anuncios})
        self.assertEqual(requested[-1], "https://villadonfadrique.sedelectronica.es/next")


if __name__ == "__main__":
    unittest.main()
