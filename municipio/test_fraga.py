"""Deterministic tests for Fraga's shared Gestiona notice-board capture."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.fraga import FragaAyuntamientoAdapter


BOARD = "https://fraga.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, procedure: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Public notice description</td>'
        '<td class="class_dateFrom">07/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Open</a></td></tr>'
    )


class FragaNoticeBoardTests(unittest.TestCase):
    def test_siua_inventory_returns_fraga_pgou_as_separate_project(self):
        cells = [
            "22112", "HUESCA", "Fraga", "Bajo Cinca / Baix Cinca", "15400",
            "", "", "PGOU", "20/05/1983", "", "", "55",
        ]
        row = "<tr>" + "".join("<td>" + value + "</td>" for value in cells) + "</tr>"
        records = FragaAyuntamientoAdapter.parse_projects(row)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["codigo_ine"], "22112")
        self.assertEqual(records[0]["fecha_aprob"], "1983-05-20")
        self.assertEqual(records[0]["modificaciones_registradas"], 55)
        self.assertIsNone(records[0]["geometry"])

    def test_non_urbanism_notice_preserves_source_metadata(self):
        page = _row(
            "11111111-1111-4111-8111-111111111111",
            "Results of public employment examination",
            "Empleo Público",
            "Selecciones de Personal",
        )
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertTrue(record["id"].startswith("gestiona-"))
        self.assertEqual(record["url"], "https://fraga.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")
        self.assertEqual(record["titulo"], "Results of public employment examination")
        self.assertEqual(record["categoria"], "Empleo Público")
        self.assertEqual(record["procedimiento"], "Selecciones de Personal")
        self.assertEqual(record["fecha_publicacion"], "2026-12-07")

    def test_reader_collects_rows_from_multiple_pages(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table><tbody>'
            + _row(first_id, "Employment results", "Empleo Público", "Selecciones")
            + '</tbody></table><a id="pager" class="more_results" '
            "href=\"/next\" onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>"
        )
        second = (
            '<table><tbody>'
            + _row(second_id, "Subsidy award", "Ayudas y Subvenciones", "Subvenciones")
            + "</tbody></table>"
        )
        seen = []

        def fetch(request):
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {first_id, second_id})
        self.assertEqual(
            {row["categoria"] for row in result.anuncios},
            {"Empleo Público", "Ayudas y Subvenciones"},
        )
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
