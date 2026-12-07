"""Deterministic parser and pagination coverage for Almoguera's Gestiona board."""

from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://almoguera.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str = "06/12/2026") -> str:
    return f'''
    <tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-7</td>
    <td class="class_folderName">Procedimiento municipal</td>
    <td class="class_boardCategory">Anuncios</td>
    <td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>
    '''


def _page(doc_id: str, title: str, more: bool) -> str:
    pager = (
        '<div><a id="more" class="more_results" '
        'onclick="wicketAjaxGet(\'/board/?wicket:interface=next\')">Más</a></div>'
        if more else ""
    )
    return (
        '<div id="AdvertisementBoardListPanel"><table>'
        + _row(doc_id, title)
        + "</table>"
        + pager
        + "</div>"
    )


class AlmogueraBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        rows = parse_rows(
            _page("11111111-1111-4111-8111-111111111111", "CONVOCATORIA DE EMPLEO", False),
            BOARD,
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "CONVOCATORIA DE EMPLEO")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(rows[0]["expediente"], "EXP-7")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_reader_follows_all_pages_and_deduplicates(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        requests = []

        def fetch(request: urllib.request.Request) -> str:
            requests.append(request.full_url)
            if len(requests) == 1:
                return _page(first_id, "BANDO MUNICIPAL", True)
            if len(requests) == 2:
                return (
                    '<ajax-response><component id="more"><![CDATA['
                    + _page(second_id, "CONVOCATORIA DE EMPLEO", True)
                    + "]]></component></ajax-response>"
                )
            return (
                '<ajax-response><component id="more"><![CDATA['
                '<div id="more" style="display:none"></div>'
                "]]></component></ajax-response>"
            )

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requests), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "BANDO MUNICIPAL", "CONVOCATORIA DE EMPLEO"
        ])


if __name__ == "__main__":
    unittest.main()
