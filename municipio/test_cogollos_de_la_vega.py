"""Deterministic tests for the Cogollos de la Vega Gestiona capture contract."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://cogollosdelavega.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


def page(rows: str, more: str = "") -> str:
    return f'<table><tbody>{rows}</tbody></table>{more}'


class CogollosBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        html = page(row(
            "11111111-1111-4111-8111-111111111111",
            "BANDO DE ANIMALES DE COMPAÑÍA", "Bandos", "Gestión de Animales", "04/08/2026",
        ))
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Bandos")
        self.assertEqual(records[0]["procedimiento"], "Gestión de Animales")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-08-04")

    def test_reads_more_than_one_page_without_filtering_categories(self):
        first = page(
            row("11111111-1111-4111-8111-111111111111", "BANDO DE ANIMALES", "Bandos", "Gestión de Animales", "04/08/2026"),
            "<a class=\"more_results\" onclick=\"wicketAjaxGet('/more',null,null)\">Mostrar más</a>",
        )
        second = page(row(
            "22222222-2222-4222-8222-222222222222", "APROBACIÓN DE PRESUPUESTO", "Hacienda", "Presupuestos", "19/07/2026",
        ))
        requested: list[str] = []

        def fake_fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({r["categoria"] for r in result.anuncios}, {"Bandos", "Hacienda"})
        self.assertEqual(requested[1], "https://cogollosdelavega.sedelectronica.es/more")


if __name__ == "__main__":
    unittest.main()
