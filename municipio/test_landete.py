"""Deterministic tests for Landete's Gestiona notice board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str = "06/12/2026") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">documento</a></td></tr>'
    )


class LandeteBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_across_pages(self):
        board = "https://landete.sedelectronica.es/board/"
        first = (
            '<table><tbody>'
            + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo público", "Empleo")
            + '</tbody></table>'
            '<div id="pager" class="more_results"><button onclick="wicketAjaxGet(\'/next\',null)">Más</button></div>'
        )
        second = (
            '<ajax-response><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            + _row("00000000-0000-0000-0000-000000000002", "Aprobación de ordenanza fiscal", "Normativa")
            + ']]></component></ajax-response>'
        )
        requests: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(board, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {row["titulo"]: row for row in result.anuncios}
        notice = by_title["Aprobación de ordenanza fiscal"]
        self.assertEqual(notice["categoria"], "Normativa")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-06")
        self.assertTrue(notice["url"].startswith("https://landete.sedelectronica.es/preview-document/"))


if __name__ == "__main__":
    unittest.main()
