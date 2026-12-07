"""Deterministic checks for Magallón's shared Gestiona notice reader."""

from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.magallon import MagallonAdapter


BOARD = "https://magallon.sedelectronica.es/board/"


def row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="{BOARD.rstrip('/')}/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">01/12/2026</td></tr>'''


def page(rows: str, more: str = "") -> str:
    return f'<table>{rows}</table>{more}'


class MagallonBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice(self) -> None:
        first = page(row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo"))
        result = read_board(BOARD, fetch=lambda request: first, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-01")
        self.assertFalse(result.truncated)

    def test_reads_multiple_pages_and_deduplicates(self) -> None:
        more = '<a class="more_results" id="pager" href="/next" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        first = page(row("11111111-1111-4111-8111-111111111111", "Primer anuncio"), more)
        second_rows = row("22222222-2222-4222-8222-222222222222", "Segundo anuncio")
        hidden = '<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else hidden.replace(
                "</ajax-response>", f"<component id=\"rows\"><![CDATA[{second_rows}]]></component></ajax-response>"
            )

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual([a["titulo"] for a in result.anuncios], ["Primer anuncio", "Segundo anuncio"])
        self.assertFalse(result.truncated)

    def test_planning_inventory_has_two_official_plan_records(self) -> None:
        links = "".join(
            f'<a href="https://magallon.es/wp-content/uploads/2022/08/{name}">{label}</a>'
            for name, label in (
                ("705-PGOU.pdf", "Memoria Justificativa"),
                ("706-PGOU.pdf", "Normas Urbanísticas"),
                ("710-MONTECILLO.pdf", "Ordenanzas"),
            )
        )
        records = MagallonAdapter.parse_projects(links)
        self.assertEqual(len(records), 2)
        self.assertEqual([len(record["documentos"]) for record in records], [2, 1])
        self.assertTrue(all(record["fecha_aprob"] is None for record in records))


if __name__ == "__main__":
    unittest.main()
