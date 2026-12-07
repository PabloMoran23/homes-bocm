from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.gestiona_board import BoardResult, read_board
from municipio.adapters.villarcayo_de_merindad_de_castilla_la_vieja import (
    EMPLOYMENT_BOARD_URL,
    PLANNING_URL,
    VillarcayoAyuntamientoAdapter,
    parse_planning_page,
)


class VillarcayoAdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.adapter = VillarcayoAyuntamientoAdapter("villarcayo-de-merindad-de-castilla-la-vieja")

    def test_notice_union_includes_non_urbanism_and_pagination(self) -> None:
        first_page = {
            "id": "gestiona-first", "titulo": "Bando de corte de agua",
            "categoria": "Anuncios", "procedimiento": "Avisos", "url": "https://example.test/1",
        }
        employment = {
            "id": "gestiona-employment", "titulo": "Convocatoria de empleo",
            "categoria": "Empleo Público", "procedimiento": "Selecciones de Personal",
            "url": "https://example.test/2",
        }
        repeated = {**first_page}
        with patch(
            "municipio.adapters.villarcayo_de_merindad_de_castilla_la_vieja.read_board",
            side_effect=[
                BoardResult("main", [first_page, employment], clicks=2, truncated=False),
                BoardResult(EMPLOYMENT_BOARD_URL, [repeated, employment], clicks=0, truncated=False),
            ],
        ) as reader:
            result = self.adapter.read_anuncios("https://villarcayomcv.sedelectronica.es/board/")
        self.assertEqual(reader.call_count, 2)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("Bando de corte de agua", [row["titulo"] for row in result.anuncios])

    def test_shared_reader_visits_second_page_and_keeps_non_urban_notice(self) -> None:
        board = "https://villarcayomcv.sedelectronica.es/board/"

        def row(doc_id: str, title: str) -> str:
            return (
                '<tr><td class="class_name">'
                f'<a href="/preview-document/{doc_id}">{title}</a></td>'
                '<td class="class_folderCode">1/2026</td></tr>'
            )

        first = (
            "<table>" + row("11111111-1111-4111-8111-111111111111", "Bando de corte de agua")
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = "<table>" + row("22222222-2222-4222-8222-222222222222", "Convocatoria de empleo") + "</table>"
        visited: list[str] = []

        def fetch(request):
            visited.append(request.full_url)
            return first if request.full_url == board else second

        result = read_board(board, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(visited, [board, "https://villarcayomcv.sedelectronica.es/next"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("Bando de corte de agua", [row["titulo"] for row in result.anuncios])

    def test_planning_parser_preserves_official_dates_and_identity(self) -> None:
        fixture = '''<table><tr><th>Libro</th><th>Instrumento</th><th>Fecha de publicación</th>
        <th>Fecha de acuerdo</th><th>Título</th></tr><tr>
        <td>PU</td><td>NUM</td><td>11/02/2015</td><td>23/12/2014</td>
        <td><a onclick="doGoBoletin('291575', '09903-PU-20150211-291575')">NORMAS URBANÍSTICAS MUNICIPALES</a></td>
        <td></td></tr></table>'''
        rows = parse_planning_page(fixture)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2015-02-11")
        self.assertEqual(rows[0]["fecha_acuerdo"], "2014-12-23")
        self.assertEqual(rows[0]["source_id"], "09903-PU-20150211-291575")
        self.assertEqual(rows[0]["url"], PLANNING_URL)

    def test_planning_parser_does_not_invent_invalid_dates(self) -> None:
        fixture = '''<tr><td>PU</td><td>NUM</td><td>31/02/2015</td><td></td>
        <td><a onclick="doGoBoletin('1', '09903-PU-20150211-1')">Modificación NUM</a></td></tr>'''
        self.assertIsNone(parse_planning_page(fixture)[0]["fecha_publicacion"])

    def test_planning_parser_keeps_older_rows_without_bulletin_link(self) -> None:
        fixture = '''<tr><td>PU</td><td>PP</td><td></td><td>26/06/1991</td>
        <td>PP SECTOR UR-19-C-X</td><td></td></tr>'''
        row = parse_planning_page(fixture)[0]
        self.assertTrue(row["id"].startswith("villarcayo-plan-"))
        self.assertIsNone(row["source_id"])
        self.assertIsNone(row["fecha_publicacion"])
        self.assertEqual(row["fecha_acuerdo"], "1991-06-26")


if __name__ == "__main__":
    unittest.main()
