"""Deterministic tests for Albinyana's shared Gestiona notice capture."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://albinyana.eadministracio.cat/board/"


def _row(doc_id: str, title: str, category: str, day: int) -> str:
    return f'''
    <tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-{day}</td>
    <td class="class_folderName">Procediment municipal</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">{title} detall</td>
    <td class="class_dateFrom">{day:02d}/12/2026</td></tr>
    '''


class AlbinyanaBoardTests(unittest.TestCase):
    def test_captures_non_urbanism_notice_without_category_filter(self):
        page = "<table>" + _row(
            "dc0f8daf-cb87-4ea5-b262-1aff20ef27d9", "Convocatòria de plaça d'administratiu", "Ocupació", 1
        ) + "</table>"
        result = read_board(BOARD, fetch=lambda request: page, sleep=lambda _delay: None)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatòria de plaça d'administratiu")
        self.assertEqual(notice["categoria"], "Ocupació")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertEqual(
            notice["url"],
            "https://albinyana.eadministracio.cat/preview-document/dc0f8daf-cb87-4ea5-b262-1aff20ef27d9",
        )

    def test_reads_all_pages_and_deduplicates_rows(self):
        first = (
            "<table>"
            + _row("dc0f8daf-cb87-4ea5-b262-1aff20ef27d9", "Convocatòria de personal", "Ocupació", 1)
            + "</table><a class=\"more_results\" onclick=\"wicketAjaxGet('/next-page')\">Més</a>"
        )
        second = "<table>" + _row(
            "f0f51f1a-860e-446d-aedf-e96dfd23d5cf", "Ajut per a entitats locals", "Subvencions", 2
        ) + "</table>"
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _delay: None)

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Convocatòria de personal", "Ajut per a entitats locals"
        ])
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
