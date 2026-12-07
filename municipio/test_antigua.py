"""Deterministic tests for Antigua's Gestiona notice-board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.antigua import AntiguaAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://antigua.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Descripción</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class AntiguaAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = _row(
            "a266540f-cb82-4833-8c09-f78faa15cb04",
            "Convocatoria de empleo público",
            "Empleo Público",
            "04/12/2026",
        )
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["url"], "https://antigua.sedelectronica.es/preview-document/a266540f-cb82-4833-8c09-f78faa15cb04")

    def test_reader_visits_multiple_pages_and_keeps_union(self):
        first = _row("11111111-1111-4111-8111-111111111111", "Bando", "Bandos", "01/12/2026") + (
            '<div class="more_results" id="id1c"><button onclick="wicketAjaxGet(\'../?x=page2\',null,null)">Mostrar más</button></div>'
        )
        second = _row("22222222-2222-4222-8222-222222222222", "Subvención", "Ayudas y Subvenciones", "02/12/2026")
        requested = []

        def fake_fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Bandos", "Ayudas y Subvenciones"})

    def test_adapter_delegates_to_shared_reader(self):
        adapter = AntiguaAyuntamientoAdapter("antigua", config={"request_delay_s": 0})
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
