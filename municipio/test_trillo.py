"""Deterministic contract tests for Trillo's shared Gestiona notice reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://trillo.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f"""<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>"""


def page(rows: str, more: bool) -> str:
    pager = ('<div class="more_results" id="pager"><a onclick="wicketAjaxGet(\'/next\')">'
             'Mostrar más</a></div>') if more else ""
    return '<table><tbody>' + rows + '</tbody></table>' + pager


class TrilloBoardReaderTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_without_filtering(self):
        html = page(row("12345678-1234-1234-1234-123456789012", "Aviso de empleo", "Empleo Público", "04/12/2026"), False)
        result = read_board(BOARD, fetch=lambda request: html, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Aviso de empleo")
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertFalse(result.truncated)

    def test_follows_all_exposed_pages_and_deduplicates(self):
        first = page(row("12345678-1234-1234-1234-123456789012", "Aviso", "Anuncios", "01/12/2026"), True)
        second = page(row("22345678-1234-1234-1234-123456789012", "Bando", "Anuncios", "02/12/2026"), True)
        third = page(row("32345678-1234-1234-1234-123456789012", "Acuerdo", "Anuncios", "03/12/2026"), False)
        pages = [first, second, third]
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return pages.pop(0)

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(requests), 3)
        self.assertEqual(result.clicks, 2)
        self.assertEqual([notice["titulo"] for notice in result.anuncios], ["Aviso", "Bando", "Acuerdo"])
        self.assertEqual(len({notice["id"] for notice in result.anuncios}), 3)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
