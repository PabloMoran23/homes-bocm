"""Deterministic tests for Montbrió del Camp's public notice capture."""
from __future__ import annotations

import unittest
from contextlib import contextmanager
from io import BytesIO
from urllib.request import Request
from unittest.mock import patch

from municipio.adapters.montbrio_del_camp import (
    LEGACY_BOARD_URL,
    MontbrioDelCampAyuntamientoAdapter,
)
from municipio.gestiona_board import BoardResult, parse_rows, read_board

BOARD = "https://montbriodelcamp.eadministracio.cat/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Procediment</td>
<td class="class_boardCategory">{category}</td><td class="class_dateFrom">{date}</td></tr>'''


class MontbrioNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_published_metadata(self):
        html = _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatòria de personal",
            "Ocupació pública",
            "03/12/2026",
        )
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Ocupació pública")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(rows[0]["expediente"], "EXP-1")

    def test_shared_reader_follows_multiple_pages_and_deduplicates(self):
        first = (
            _row("11111111-1111-4111-8111-111111111111", "Convocatòria", "Ocupació pública", "03/12/2026")
            + '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next-1\')">Mostrar más</a>'
        )
        page_two = (
            _row("22222222-2222-4222-8222-222222222222", "Calendari fiscal", "Tributs", "02/12/2026")
            + '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next-2\')">Mostrar más</a>'
        )
        page_three = _row(
            "33333333-3333-4333-8333-333333333333", "Aprovació inicial", "Urbanisme", "01/12/2026"
        )
        bodies = {
            BOARD: first,
            "https://montbriodelcamp.eadministracio.cat/next-1": (
                '<ajax-response><component id="rows">'
                + page_two.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                + "</component></ajax-response>"
            ),
            "https://montbriodelcamp.eadministracio.cat/next-2": (
                '<ajax-response><component id="rows">'
                + page_three.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                + "</component></ajax-response>"
            ),
        }
        visited = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return bodies[request.full_url]

        result = read_board(BOARD, fetch=fetch, sleep=lambda _delay: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, [BOARD, "https://montbriodelcamp.eadministracio.cat/next-1", "https://montbriodelcamp.eadministracio.cat/next-2"])

    def test_official_legacy_archive_gap_marks_union_truncated(self):
        adapter = MontbrioDelCampAyuntamientoAdapter("montbrio-del-camp")
        sample = BoardResult(BOARD, [{"id": "current"}], 0, False)
        original_read = __import__("municipio.adapters.montbrio_del_camp", fromlist=["read_board"])
        old_read = original_read.read_board
        original_read.read_board = lambda *_args, **_kwargs: sample

        @contextmanager
        def fake_open(_request, timeout):
            self.assertEqual(timeout, 30)
            yield BytesIO("e-TAULER - Consorci Administració Oberta de Catalunya".encode("utf-8"))

        try:
            with patch("municipio.adapters.montbrio_del_camp.urlopen", fake_open):
                result = adapter.read_anuncios(BOARD)
        finally:
            original_read.read_board = old_read
        self.assertEqual(LEGACY_BOARD_URL, "https://tauler.seu.cat/inici.do?idens=4308840003")
        self.assertEqual(result.anuncios, [{"id": "current"}])
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
