"""Deterministic contract tests for the Òdena Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procediment genèric</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Publicació municipal</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class OdenaNoticeBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_metadata(self) -> None:
        document_id = "bbd293e1-86ad-4fe9-9b67-a6552dba1d23"
        first = (
            "<table>"
            + _row(document_id, "Anunci de convocatòria d'una borsa de treball", "Recursos humans", "04/12/2026")
            + "</table>"
        )
        records = parse_rows(first, "https://odena.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice["titulo"], "Anunci de convocatòria d'una borsa de treball")
        self.assertEqual(notice["categoria"], "Recursos humans")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(notice["url"], f"https://odena.sedelectronica.es/preview-document/{document_id}")

    def test_reads_more_than_one_page(self) -> None:
        first_id = "bbd293e1-86ad-4fe9-9b67-a6552dba1d23"
        second_id = "01234567-89ab-cdef-0123-456789abcdef"
        page1 = (
            "<table>" + _row(first_id, "Notice first page", "General", "01/12/2026") + "</table>"
            '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next-page\')">More</a>'
        )
        page2 = "<table>" + _row(second_id, "Notice second page", "Contractació", "02/12/2026") + "</table>"
        responses = [page1, page2]
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return responses.pop(0)

        result = read_board(
            "https://odena.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
            delay_s=0,
        )
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Notice first page", "Notice second page"])


if __name__ == "__main__":
    unittest.main()
