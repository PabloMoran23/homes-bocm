"""Deterministic tests for Valverde del Majano's shared Gestiona board setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board

BOARD = "https://valverdedelmajano.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="{BOARD.rstrip('/')}/preview-document/{doc_id}" title="{title}">{title}</a></td>
    <td class="class_dateFrom">{date}</td><td class="class_boardCategory">{category}</td></tr>'''


def page(row_html: str, more: str = "") -> str:
    button = f'<div id="pager"><a id="pager" class="more_results" href="#" onclick="wicketAjaxGet(\'{more}\',null,null)">Mostrar más</a></div>' if more else ""
    return f'<table class="AdvertisementBoardListPanel">{row_html}</table>{button}'


class ValverdeBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_without_filtering(self):
        html = page(row("50b3c65e-d340-4820-a453-9ccaae729fd4", "Aprobación padrón fiscal", "Anuncios", "11/11/2026"))
        result = read_board(BOARD, fetch=lambda req: html, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Aprobación padrón fiscal")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-11")
        self.assertFalse(result.truncated)

    def test_reads_all_pages(self):
        first_id = "50b3c65e-d340-4820-a453-9ccaae729fd4"
        second_id = "60b3c65e-d340-4820-a453-9ccaae729fd5"
        first = page(row(first_id, "Bando de fiestas", "Bandos", "01/10/2026"), "../?page=2")
        second = row(second_id, "Aprobación inicial del plan", "Urbanismo", "02/10/2026")
        hidden_pager = '<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component><component id="rows"><![CDATA[' + second + ']]></component></ajax-response>'
        calls = []

        def fetch(req: Request) -> str:
            calls.append(req.full_url)
            return first if len(calls) == 1 else hidden_pager

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("Urbanismo", {a.get("categoria") for a in result.anuncios})


if __name__ == "__main__":
    unittest.main()
