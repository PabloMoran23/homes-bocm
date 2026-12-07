"""Deterministic tests for Cabezuela del Valle's Gestiona notice contract."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://cabezueladelvalle.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">'
        + title
        + '</a></td><td class="class_folderCode">EXP-1</td>'
        + '<td class="class_folderName">Procedimiento municipal</td>'
        + '<td class="class_boardCategory">'
        + category
        + '</td><td class="class_description">Descripción</td>'
        + '<td class="class_dateFrom">'
        + date
        + "</td></tr>"
    )


class CabezuelaNoticeTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        html = row(
            "80194f53-2962-4294-a364-a53a6d5cc7b8",
            "Aprobación definitiva del presupuesto",
            "Presupuesto",
            "03/12/2026",
        )
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["categoria"], "Presupuesto")
        self.assertEqual(record["procedimiento"], "Procedimiento municipal")
        self.assertEqual(record["fecha_publicacion"], "2026-12-03")
        self.assertEqual(
            record["url"],
            "https://cabezueladelvalle.sedelectronica.es/preview-document/80194f53-2962-4294-a364-a53a6d5cc7b8",
        )
        self.assertTrue(record["id"].startswith("gestiona-"))

    def test_reader_collects_all_rows_across_more_results_pages(self):
        first_id = "80194f53-2962-4294-a364-a53a6d5cc7b8"
        second_id = "276b0fdb-aaf4-4cf8-bda3-6cf4739e444c"
        first = (
            row(first_id, "Presupuesto", "Presupuesto", "03/12/2026")
            + '<a class="more_results" href="javascript:wicketAjaxGet(\'/board?x=next\')">Mostrar más</a>'
        )
        second = '<ajax-response><component id="results">' + row(
            second_id, "Ordenanza", "Ordenanzas y reglamentos", "03/12/2026"
        ) + "</component></ajax-response>"
        responses = iter((first, second))
        requests_seen: list[urllib.request.Request] = []

        def fetch(request: urllib.request.Request) -> str:
            requests_seen.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {item["documento_id"] for item in result.anuncios}, {first_id, second_id}
        )
        self.assertEqual(requests_seen[1].get_header("Wicket-ajax"), "true")


if __name__ == "__main__":
    unittest.main()
