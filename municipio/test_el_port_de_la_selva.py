"""Deterministic tests for El Port de la Selva's shared Gestiona board setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://elportdelaselva.eadministracio.cat/board/"


def _row(doc_id: str, title: str, category: str, publish: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procediment</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripció pública</td>'
        '<td class="class_dateFrom">' + publish + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Veure</a></td></tr>'
    )


class ElPortDeLaSelvaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = _row(
            "3ac920a3-4a31-4a0c-8b09-4d9b782ce39d",
            "Convocatòria sessió ordinària del Ple",
            "Òrgans de govern",
            "03/12/2026",
        )
        [notice] = parse_rows(page, BOARD)
        self.assertEqual(notice["titulo"], "Convocatòria sessió ordinària del Ple")
        self.assertEqual(notice["categoria"], "Òrgans de govern")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notice["expediente"], "EXP-1")
        self.assertEqual(notice["url"], "https://elportdelaselva.eadministracio.cat/preview-document/3ac920a3-4a31-4a0c-8b09-4d9b782ce39d")

    def test_reads_all_pages_and_deduplicates_wicket_rows(self):
        one = "11111111-1111-4111-8111-111111111111"
        two = "22222222-2222-4222-8222-222222222222"
        first = (
            "<table>" + _row(one, "Anunci primer", "Anuncis", "01/12/2026") + "</table>"
            '<a class="more_results" id="pager" href="#" '
            'onclick="wicketAjaxGet(\'/next-page\')">Mostrar més</a>'
        )
        second = "<ajax-response>" + _row(two, "Acord de ple", "Òrgans de govern", "02/12/2026") + "</ajax-response>"
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {one, two})
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
