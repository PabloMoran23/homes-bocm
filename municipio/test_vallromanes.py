"""Deterministic tests for Vallromanes' official municipal notice board."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://vallromanes.eadministracio.cat/board/"
DOC_A = "11111111-1111-4111-8111-111111111111"
DOC_B = "22222222-2222-4222-8222-222222222222"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name"><a href="https://vallromanes.eadministracio.cat/'
        f'preview-document/{doc_id}">{title}</a></td>'
        f'<td class="class_folderCode">42/2026</td><td class="class_folderName">'
        f'Procés selectiu</td><td class="class_boardCategory">{category}</td>'
        f'<td class="class_description">{title} descriptiu</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class VallromanesBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_original_metadata(self):
        page = '<table>' + _row(DOC_A, "Convocatòria de personal", "Ocupació pública", "05/12/2026") + '</table>'

        result = read_board(BOARD, fetch=lambda request: page, sleep=lambda _: None)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatòria de personal")
        self.assertEqual(notice["categoria"], "Ocupació pública")
        self.assertEqual(notice["procedimiento"], "Procés selectiu")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-05")
        self.assertEqual(notice["url"], f"https://vallromanes.eadministracio.cat/preview-document/{DOC_A}")

    def test_follows_wicket_pagination_and_deduplicates_rows(self):
        first = (
            '<table>' + _row(DOC_A, "Convocatòria de personal", "Ocupació pública", "05/12/2026") + '</table>'
            '<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'/next\')">Veure més</button></div>'
        )
        second = (
            '<ajax-response><component id="table"><![CDATA['
            + '<table>' + _row(DOC_A, "Convocatòria de personal", "Ocupació pública", "05/12/2026")
            + _row(DOC_B, "Aprovació inicial del POUM", "Urbanisme", "04/12/2026")
            + '</table>]]></component></ajax-response>'
        )
        requested = []

        def fetch(request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["documento_id"] for notice in result.anuncios}, {DOC_A, DOC_B})
        self.assertEqual(len(result.anuncios), 2)


if __name__ == "__main__":
    unittest.main()
