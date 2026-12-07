"""Deterministic tests for the Ibros Gestiona board configuration and reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://ibros.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, description: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Información pública</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">' + description + '</td>'
        '<td class="class_dateFrom">04/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class IbrosBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_original_metadata(self):
        page = _row(
            "11111111-1111-4111-8111-111111111111",
            "Exposición del presupuesto municipal",
            "Presupuesto",
            "Información pública de las cuentas.",
        )
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["categoria"], "Presupuesto")
        self.assertEqual(notice["procedimiento"], "Información pública")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(notice["url"], "https://ibros.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")
        self.assertFalse(result.truncated)

    def test_reads_all_pages_and_deduplicates(self):
        first = (
            _row("11111111-1111-4111-8111-111111111111", "Anuncio de empleo", "Empleo Público", "Convocatoria")
            + '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/board/page2\')">Mostrar más</a>'
        )
        second = (
            '<ajax-response><component id="items"><![CDATA['
            + _row("22222222-2222-4222-8222-222222222222", "Aprobación de presupuesto", "Presupuesto", "Cuenta general")
            + _row("11111111-1111-4111-8111-111111111111", "Anuncio de empleo", "Empleo Público", "Convocatoria")
            + "]]></component></ajax-response>"
        )
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("/board/page2", calls[1])
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Empleo Público", "Presupuesto"})


if __name__ == "__main__":
    unittest.main()
