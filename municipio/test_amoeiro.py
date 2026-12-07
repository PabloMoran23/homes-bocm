"""Deterministic tests for Amoeiro's official board and planning adapter."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.amoeiro import parse_planning_records
from municipio.gestiona_board import read_board


def _row(title: str, doc_id: str, *, category: str = "", procedure: str = "", date: str = "") -> str:
    values = {
        "class_folderCode": "",
        "class_folderName": procedure,
        "class_boardCategory": category,
        "class_description": "",
        "class_dateFrom": date,
    }
    cells = "".join(f'<td class="{name}">{value}</td>' for name, value in values.items())
    return f'<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>' + cells + "</tr>"


class AmoeiroTests(unittest.TestCase):
    def test_planning_inventory_has_stable_official_links(self):
        records = parse_planning_records()
        self.assertEqual(len(records), 3)
        self.assertEqual(len({record["id"] for record in records}), len(records))
        self.assertTrue(all(record["url"].startswith("https://") for record in records))
        self.assertTrue(all(record["fecha"] is None for record in records))
        self.assertEqual(records[0]["fecha_aprob"], "2007-09-07")
        self.assertEqual(records[2]["fase"], "evaluación ambiental estratégica simplificada")

    def test_non_urbanism_notice_and_second_board_page_are_captured(self):
        board = "https://amoeiro.sedelectronica.es/board/"
        first = (
            '<table><tbody>'
            + _row("NOTIFICACIÓN CONCELLO DE AMOEIRO", "11111111-1111-1111-1111-111111111111", category="Notificaciones")
            + '</tbody></table><a class="more_results" href="javascript:wicketAjaxGet(\'/board/?next=2\')">Más</a>'
        )
        second = '<table><tbody>' + _row("DECRETO de aprobación de calendario", "22222222-2222-2222-2222-222222222222", category="Organización y funcionamiento", procedure="Calendario fiscal", date="11/02/2026") + "</tbody></table>"
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        notice = next(row for row in result.anuncios if row["titulo"].startswith("NOTIFICACIÓN"))
        self.assertEqual(notice["categoria"], "Notificaciones")
        dated = next(row for row in result.anuncios if row.get("fecha_publicacion") == "2026-02-11")
        self.assertEqual(dated["procedimiento"], "Calendario fiscal")


if __name__ == "__main__":
    unittest.main()
