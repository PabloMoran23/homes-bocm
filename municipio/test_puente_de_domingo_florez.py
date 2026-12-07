"""Deterministic tests for the Puente de Domingo Flórez notice adapter."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.puente_de_domingo_florez import (
    PuenteDeDomingoFlorezAyuntamientoAdapter,
)
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://puentededomingoflorez.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">06/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '">Documento</a></tr>'
    )


class PuenteDeDomingoFlorezAdapterTests(unittest.TestCase):
    def test_parse_includes_non_urbanism_notice_and_original_metadata(self) -> None:
        html = _row(
            "53a3c7d9-d8db-4f9b-9f5a-9e2174676fe2",
            "Convocatoria de ayudas a la natalidad",
            "Ayudas y Subvenciones",
        )
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Ayudas y Subvenciones")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(
            rows[0]["url"],
            "https://puentededomingoflorez.sedelectronica.es/preview-document/"
            "53a3c7d9-d8db-4f9b-9f5a-9e2174676fe2",
        )

    def test_reader_visits_second_page_and_adapter_delegates(self) -> None:
        page1 = (
            _row("53a3c7d9-d8db-4f9b-9f5a-9e2174676fe2", "Aviso municipal", "Anuncios")
            + '<a class="more_results" href="/next" '
            'onclick="wicketAjaxGet(\'/next\', function() {})">Mostrar más</a>'
        )
        page2 = (
            "<ajax-response><component id=\"rows\"><![CDATA["
            + _row("827f94eb-a2b5-47b8-9478-7198ebcc73a7", "Ayuda natalidad", "Subvenciones")
            + "]]></component></ajax-response>"
        )
        requested: list[str] = []

        def fake_fetch(request: Request) -> str:
            requested.append(request.full_url)
            return page1 if len(requested) == 1 else page2

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requested, [BOARD, "https://puentededomingoflorez.sedelectronica.es/next"])

        adapter = PuenteDeDomingoFlorezAyuntamientoAdapter("puente-de-domingo-florez")
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
