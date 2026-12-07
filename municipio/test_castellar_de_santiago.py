"""Deterministic tests for the shared Gestiona announcement reader wiring."""

from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://castellardesantiago.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name"><a href="'
        f"/preview-document/{doc_id}"
        f'">{title}</a></td><td class="class_boardCategory">{category}</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class CastellarGestionaReaderTests(unittest.TestCase):
    def test_reads_non_urbanism_notice(self) -> None:
        page = (
            "<html>"
            + _row(
                "00000000-0000-0000-0000-000000000001",
                "Convocatoria de empleo público",
                "Empleo Público",
                "06/12/2026",
            )
            + "</html>"
        )
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-06")
        self.assertFalse(result.truncated)

    def test_reads_next_page(self) -> None:
        first = (
            "<html>"
            + _row(
                "00000000-0000-0000-0000-000000000002",
                "Aprobación de ordenanza",
                "Normativa",
                "01/12/2026",
            )
            + '<a id="pager" class="more_results" '
            + 'onclick="wicketAjaxGet(\'/next\')">Mostrar más</a></html>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row(
                "00000000-0000-0000-0000-000000000003",
                "Oferta de empleo",
                "Empleo Público",
                "02/12/2026",
            )
            + "]]></component></ajax-response>"
        )
        requested: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["categoria"], "Empleo Público")
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
