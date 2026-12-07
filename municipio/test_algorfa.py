"""Deterministic tests for Algorfa's shared Gestiona notice reader."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.algorfa import AlgorfaAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento de prueba</td>'
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + "</td>"
        '<a href="/preview-document/' + doc_id + '">Documento</a></tr>'
    )


class AlgorfaNoticeReaderTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        board = "https://algorfa.sedelectronica.es/board/"
        first = (
            '<table><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Bases bolsa de empleo", "Empleo", "04/12/2026")
            + '</tbody></table><a class="more_results" onclick="wicketAjaxGet(\'/board/page2\')">Más</a>'
        )
        second = (
            '<table><tbody>'
            + _row("22222222-2222-4222-8222-222222222222", "Aprobación modificación presupuestaria", "Presupuesto", "03/12/2026")
            + "</tbody></table>"
        )
        requests: list[str] = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(board, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([item["titulo"] for item in result.anuncios], [
            "Bases bolsa de empleo", "Aprobación modificación presupuestaria",
        ])
        self.assertEqual(result.anuncios[1]["categoria"], "Presupuesto")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(all(item["id"].startswith("gestiona-") for item in result.anuncios))

    def test_adapter_delegates_to_shared_reader(self):
        adapter = AlgorfaAyuntamientoAdapter("algorfa")
        self.assertEqual(adapter.base_url, "https://algorfa.sedelectronica.es")
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
