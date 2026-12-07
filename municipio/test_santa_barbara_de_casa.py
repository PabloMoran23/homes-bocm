"""Deterministic tests for Santa Bárbara de Casa's official sources."""
from __future__ import annotations

import unittest
from municipio.adapters.santa_barbara_de_casa import SantaBarbaraDeCasaAdapter
from municipio.gestiona_board import parse_rows, read_board

BOARD = "https://santabarbaradecasa.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, day: int) -> str:
    return f'''<tr><td class="class_name"><a href="https://santabarbaradecasa.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">562/2026</td><td class="class_folderName">Actividades o Cursos</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Aviso municipal</td>
    <td class="class_dateFrom">{day:02d}/12/2026</td></tr>'''


class SantaBarbaraDeCasaTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = _row("11111111-1111-4111-8111-111111111111", "Bando de actividad", "Bandos", 1)
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")
        self.assertIn("preview-document/11111111-1111-4111-8111-111111111111", rows[0]["url"])

    def test_shared_reader_follows_additional_board_page(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = '<table><tbody>' + _row(first_id, "Bando", "Bandos", 1) + '</tbody></table>' + \
            '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\',null,null)">Mostrar más</a>'
        second = '<table><tbody>' + _row(second_id, "Anuncio de empleo", "Empleo", 2) + '</tbody></table>'
        requests = []

        def fake_fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Bandos", "Empleo"})

    def test_planning_record_has_stable_id_and_no_inferred_dates_or_geometry(self):
        first = SantaBarbaraDeCasaAdapter.planning_records()[0]
        second = SantaBarbaraDeCasaAdapter.planning_records()[0]
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(first["codigo_ine"], "21068")
        self.assertIsNone(first["fecha_publicacion"])
        self.assertIsNone(first["lat"])
        self.assertIsNone(first["geometry"])


if __name__ == "__main__":
    unittest.main()
