"""Deterministic parser and paging tests for Olula del Río capture."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.olula_del_rio import BOARD_URL, OlulaDelRioAdapter
from municipio.gestiona_board import BoardResult, parse_rows, read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://oluladelrio.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento general</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class OlulaDelRioTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        page = '<table><tbody>' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo público",
            "Empleo Público",
            "03/12/2026",
        ) + '</tbody></table>'
        rows = parse_rows(page, BOARD_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(rows[0]["expediente"], "EXP-1")
        self.assertEqual(rows[0]["url"], "https://oluladelrio.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_shared_reader_follows_multiple_pages(self):
        first = '<table><tbody>' + _row(
            "11111111-1111-4111-8111-111111111111", "Convocatoria", "Empleo Público", "03/12/2026"
        ) + '</tbody></table><a class="more_results" id="more" href="javascript:wicketAjaxGet(\'/next\')">Más</a>'
        second = '<table><tbody>' + _row(
            "22222222-2222-4222-8222-222222222222", "Aprobación de ordenanza", "Normas", "02/12/2026"
        ) + '</tbody></table>'
        responses = iter((first, '<ajax-response><component id="rows"><![CDATA[' + second + ']]></component></ajax-response>'))
        seen = []

        def fetch(request):
            seen.append(request.full_url)
            return next(responses)

        result = read_board(BOARD_URL, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(seen, [BOARD_URL, "https://oluladelrio.sedelectronica.es/next"])

    def test_adapter_marks_unreadable_public_archive_as_partial(self):
        active = BoardResult(BOARD_URL, [{"id": "x", "titulo": "Bando"}], 0, False)
        adapter = OlulaDelRioAdapter("olula-del-rio", {})
        with patch("municipio.adapters.olula_del_rio.read_board", return_value=active):
            result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(result.anuncios, active.anuncios)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
