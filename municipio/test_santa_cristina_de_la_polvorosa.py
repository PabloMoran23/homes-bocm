"""Deterministic parser and pagination checks for the municipal notice source."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://aytosantacristinadelapolvorosa.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">06/12/2026</td></tr>'''


class SantaCristinaAdapterTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        rows = parse_rows(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Recursos Humanos"), BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["categoria"], "Recursos Humanos")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertTrue(rows[0]["id"].startswith("gestiona-"))

    def test_shared_reader_visits_all_pages_and_deduplicates(self):
        first = f'''<html><table>{_row("00000000-0000-0000-0000-000000000001", "Oferta pública", "Anuncios")}</table>
        <a class="more_results" href="#" onclick="wicketAjaxGet('/next-page')">Mostrar más</a></html>'''
        second = f'''<ajax-response><table>{_row("00000000-0000-0000-0000-000000000002", "Bandos municipales", "Anuncios")}</table></ajax-response>'''
        requests: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Oferta pública", "Bandos municipales"])


if __name__ == "__main__":
    unittest.main()
