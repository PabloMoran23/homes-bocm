"""Deterministic contract tests for the Uruñuela Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://urunuela.sedelectronica.es/board/"


def row(doc_id: str, title: str, procedure: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Notice description</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">PDF</a></td></tr>'
    )


class UrunuelaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = (
            '<table><tbody>'
            + row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "Bolsa de empleo", "Empleo", "Personal")
            + "</tbody></table>"
        )
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return page

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Bolsa de empleo")
        self.assertEqual(notice["procedimiento"], "Empleo")
        self.assertEqual(notice["categoria"], "Personal")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(notice["url"], "https://urunuela.sedelectronica.es/preview-document/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_reads_all_pages_and_deduplicates(self):
        first = (
            '<table><tbody>'
            + row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "Bolsa de empleo", "Empleo", "Personal")
            + '</tbody></table><a class="more_results" href="#" '
            "onclick=\"wicketAjaxGet('/next-page',null,null,null)\">Mostrar más</a>"
        )
        second = (
            "<ajax-response><component id=\"rows\"><![CDATA["
            '<table><tbody>'
            + row("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "Aprobación de presupuesto", "Hacienda", "Anuncios")
            + row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "Bolsa de empleo", "Empleo", "Personal")
            + "</tbody></table>]]></component></ajax-response>"
        )
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Bolsa de empleo", "Aprobación de presupuesto"])


if __name__ == "__main__":
    unittest.main()
