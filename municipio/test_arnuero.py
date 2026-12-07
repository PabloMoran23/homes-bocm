"""Deterministic tests for Arnuero's official Gestiona notice board adapter."""
from __future__ import annotations

import unittest
from unittest.mock import patch
from urllib.request import Request

from municipio.adapters.arnuero import ArnueroAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, parse_rows, read_board


BOARD = "https://arnuero.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento municipal</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción de la publicación</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class ArnueroAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = row(
            "11111111-1111-4111-8111-111111111111",
            "Aprobación inicial del presupuesto municipal",
            "Presupuesto",
            "08/12/2026",
        )
        notices = parse_rows(html, BOARD)
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["categoria"], "Presupuesto")
        self.assertEqual(notices[0]["fecha_publicacion"], "2026-12-08")
        self.assertTrue(notices[0]["url"].startswith("https://"))

    def test_reader_follows_more_results_and_returns_union(self):
        first = (
            row("11111111-1111-4111-8111-111111111111", "Aviso municipal", "Anuncios", "01/12/2026")
            + "<a class=\"more_results\" onclick=\"wicketAjaxGet('/next-page')\">Mostrar más</a>"
        )
        second = row(
            "22222222-2222-4222-8222-222222222222",
            "Convocatoria de empleo",
            "Empleo",
            "02/12/2026",
        )
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "Convocatoria de empleo")
        self.assertEqual(calls, [BOARD, "https://arnuero.sedelectronica.es/next-page"])

    def test_adapter_uses_board_result_contract(self):
        expected = BoardResult(BOARD, [], 0, False)
        with patch("municipio.adapters.arnuero.read_board", return_value=expected) as reader:
            result = ArnueroAyuntamientoAdapter("arnuero", {"request_delay_s": 0}).read_anuncios(BOARD)
        reader.assert_called_once()
        self.assertEqual(reader.call_args.args[0], BOARD)
        self.assertEqual(result.board_url, BOARD)
        self.assertIsInstance(result.anuncios, list)
        self.assertIsInstance(result.clicks, int)
        self.assertIsInstance(result.truncated, bool)


if __name__ == "__main__":
    unittest.main()
