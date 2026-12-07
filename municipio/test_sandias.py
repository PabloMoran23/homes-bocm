"""Deterministic parser and pagination tests for Sandiás."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.sandias import parse_planning
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, procedure: str, published: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP/1</td><td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Detalle público</td>
    <td class="class_dateFrom">{published}</td></tr>'''


class SandiasAdapterTests(unittest.TestCase):
    def test_planning_row_has_explicit_date_and_no_geometry(self) -> None:
        html = '''<table><tr><th>INE</th><th>Concello</th><th>Figura</th><th>Data</th><th>Estado</th></tr>
        <tr><td>32077</td><td>Sandiás</td><td>Plan xeral de ordenación municipal</td><td>2007-07-13</td>
        <td>Planeamento xeral adaptado á LOUG</td><td><a href="inventario.php?inv=1&amp;idconcello=32077">Abrir</a></td></tr></table>'''
        record = parse_planning(html)[0]
        self.assertEqual("2007-07-13", record["fecha_aprob"])
        self.assertTrue(record["url_documento"].endswith("idconcello=32077"))
        self.assertIsNone(record["lat"])
        self.assertIsNone(record["geometry"])

    def test_notice_parser_keeps_non_urbanism_notice(self) -> None:
        html = _row("123e4567-e89b-12d3-a456-426614174000", "BANDO transporte", "Bandos", "Actos públicos", "04/12/2026")
        rows = read_board("https://sandias.sedelectronica.gal/board/", fetch=lambda request: html, sleep=lambda _: None)
        self.assertEqual(1, len(rows.anuncios))
        self.assertEqual("Bandos", rows.anuncios[0]["categoria"])
        self.assertEqual("2026-12-04", rows.anuncios[0]["fecha_publicacion"])

    def test_shared_reader_visits_each_notice_page(self) -> None:
        first_id = "123e4567-e89b-12d3-a456-426614174000"
        second_id = "123e4567-e89b-12d3-a456-426614174001"
        first = _row(first_id, "BANDO festa", "Bandos", "Actos públicos", "04/12/2026") + '''
        <div class="more_results"><a href="/next" onclick="wicketAjaxGet('/next', null, null)">Mostrar máis</a></div>'''
        second = _row(second_id, "Acta do Pleno", "Órganos de goberno", "Convocatoria de O Pleno", "03/12/2026")
        requests: list[str] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board("https://sandias.sedelectronica.gal/board/", fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(2, len(requests))
        self.assertEqual(2, len(result.anuncios))
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
