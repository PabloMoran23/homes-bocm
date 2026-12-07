"""Deterministic tests for Anchuelo's shared Gestiona board reader setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://anchuelo.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Avisos generales</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Aviso municipal</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class AnchueloBoardReaderTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_without_category_filtering(self) -> None:
        doc_id = "31db9002-75ec-4d8b-9e36-6b6431744948"
        page = (
            "<html><table>"
            + _row(doc_id, "Calendario fiscal 2026", "Anuncios", "08/01/2026")
            + "</table></html>"
        )
        result = read_board(
            BOARD,
            fetch=lambda request: page,
            sleep=lambda _: None,
            delay_s=0,
        )
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        row = result.anuncios[0]
        self.assertEqual(row["titulo"], "Calendario fiscal 2026")
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["fecha_publicacion"], "2026-01-08")
        self.assertTrue(row["url"].startswith("https://anchuelo.sedelectronica.es/preview-document/"))

    def test_reads_all_pages_and_deduplicates_records(self) -> None:
        id1 = "31db9002-75ec-4d8b-9e36-6b6431744948"
        id2 = "41db9002-75ec-4d8b-9e36-6b6431744949"
        first = (
            "<html><table>" + _row(id1, "Calendario fiscal", "Anuncios", "08/01/2026")
            + "</table><a id=\"pager\" class=\"more_results\" "
            "onclick=\"wicketAjaxGet('/page-two')\">Más</a></html>"
        )
        second = (
            "<ajax-response><component id=\"pager\"><![CDATA["
            "<table>" + _row(id2, "Convocatoria de pleno", "Órganos de gobierno", "09/01/2026")
            + "</table><div id=\"pager\" style=\"display:none\"></div>"
            "]]></component></ajax-response>"
        )
        seen: list[str] = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if request.full_url == BOARD else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {id1, id2})
        self.assertIn("https://anchuelo.sedelectronica.es/page-two", seen)


if __name__ == "__main__":
    unittest.main()
