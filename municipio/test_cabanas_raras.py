"""Deterministic tests for the Cabañas Raras municipal adapter."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.cabanas_raras import (
    BOARD_URL,
    CabanasRarasAyuntamientoAdapter,
)
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, procedure: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">59/2026</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Aviso municipal</td>'
        '<td class="class_dateFrom">20/11/2026</td>'
        '<a href="/preview-document/' + doc_id + '">documento</a></tr>'
    )


class CabanasRarasAdapterTests(unittest.TestCase):
    def test_adapter_uses_shared_board_reader(self) -> None:
        adapter = CabanasRarasAyuntamientoAdapter(
            "cabanas-raras", config={"request_delay_s": 0}, base_url=BOARD_URL
        )
        expected = object()
        with patch("municipio.adapters.cabanas_raras.read_board", return_value=expected) as reader:
            result = adapter.read_anuncios(BOARD_URL)
        self.assertIs(result, expected)
        reader.assert_called_once_with(BOARD_URL, delay_s=0.4, insecure_ssl=False)

    def test_non_urbanism_notice_preserves_source_fields(self) -> None:
        # A household waste collection notice is an ordinary non-planning notice.
        html = _row(
            "54ee73cc-44b0-47e0-813a-94d4105395b6",
            "AVISO COBRO BASURA TERCER TRIMESTRE",
            "Anuncios",
            "Procedimiento Genérico",
        )
        from municipio.gestiona_board import parse_rows

        rows = parse_rows(html, BOARD_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "AVISO COBRO BASURA TERCER TRIMESTRE")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-20")
        self.assertTrue(rows[0]["url"].startswith("https://cabanasraras.sedelectronica.es/"))

    def test_shared_reader_visits_all_pages(self) -> None:
        first = (
            '<table><tbody>'
            + _row("54ee73cc-44b0-47e0-813a-94d4105395b6", "AVISO BASURA", "Anuncios", "Procedimiento Genérico")
            + '</tbody></table><a class="more_results" href="/next" wicketAjaxGet("/next")>Mostrar más</a>'
        )
        second = (
            '<table><tbody>'
            + _row("e2304dd9-328d-434d-9329-7aed642c35de", "ACTA PLENO", "Órganos de gobierno", "Convocatoria de Pleno")
            + "</tbody></table>"
        )
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD_URL, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("/next", calls[1])
        self.assertEqual(result.anuncios[1]["categoria"], "Órganos de gobierno")


if __name__ == "__main__":
    unittest.main()
