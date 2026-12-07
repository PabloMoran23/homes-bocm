"""Deterministic contract tests for Almadén's Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.almaden import read_empleo_archive
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://almaden.sedelectronica.es/board/"


def _row(doc: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-2026/01</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc + '">document</a></td></tr>'
    )


def _page(row: str, more: bool) -> str:
    pager = ("<a class=\"more_results\" onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>"
             if more else '')
    return '<table>' + row + '</table>' + pager


class AlmadenNoticeTests(unittest.TestCase):
    def test_keeps_non_urbanism_notices_and_source_category(self):
        html = _page(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo"), False)
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertTrue(rows[0]["url"].startswith("https://almaden.sedelectronica.es/preview-document/"))

    def test_reader_follows_next_page_and_retains_both(self):
        pages = [
            _page(_row("00000000-0000-0000-0000-000000000001", "Bando", "Información pública"), True),
            '<ajax-response><component id="page"><![CDATA[' +
            _page(_row("00000000-0000-0000-0000-000000000002", "Bases de ayuda", "Subvenciones"), True) +
            ']]></component></ajax-response>',
        ]
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return pages.pop(0)

        result = read_board(BOARD, max_clicks=1, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual([r["titulo"] for r in result.anuncios], ["Bando", "Bases de ayuda"])
        self.assertTrue(result.truncated)  # a further page was explicitly exposed

    def test_employment_archive_follows_all_numbered_pages(self):
        base = "https://www.ayto-almaden.com/empleo-ayuntamiento-almaden.php?Buscar_por=&Desde=&Hasta=&Pagina="

        def page(number, title, date):
            return (f'<div class="item-services"><a href="/empleo-almaden/{number}">'
                    f'<h4>{date} - Empleo</h4></a>'
                    f'<div class="caption"><p><h5>{title}</h5>Descripción de la convocatoria</p></div></div>'
                    f'<a href="{base}1">1</a><a href="{base}2">2</a>')

        class Response:
            def __init__(self, url, body):
                self.url, self.text = url, body
            def raise_for_status(self):
                return None

        content = {
            base + "1": page("uno", "Oferta de empleo", "14-02-2026"),
            base + "2": page("dos", "Convocatoria de ayuda", "03-03-2026"),
        }
        calls = []

        def fetch(url):
            calls.append(url)
            return Response(url, content[url])

        rows, pages, truncated = read_empleo_archive(fetch, base + "1")
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(calls), 2)
        self.assertEqual([r["titulo"] for r in rows], ["Oferta de empleo", "Convocatoria de ayuda"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-14")


if __name__ == "__main__":
    unittest.main()
