"""Deterministic tests for Simancas source parsers and Gestiona pagination."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.simancas import parse_planning_page
from municipio.gestiona_board import read_board


class SimancasParserTests(unittest.TestCase):
    def test_planning_page_preserves_metadata_and_explicit_dates(self):
        page = '''<table class="cuadroAplicacion"><tr><th>Libro</th></tr>
        <tr><td>GU</td><td>PAU</td><td><a onclick="doGoBoletin('12345', '47161-GU-20261019-12345')">19/10/2026</a></td>
        <td>13/10/2026</td><td>PROYECTO DE ACTUACIÓN DEL SECTOR 6.</td><td></td></tr></table>'''
        [record] = parse_planning_page(page)
        self.assertEqual(record["id"], "simancas-plau-12345")
        self.assertEqual(record["fecha_publicacion"], "2026-10-19")
        self.assertEqual(record["fecha_acuerdo"], "2026-10-13")
        self.assertEqual(record["instrumento"], "PAU")
        self.assertEqual(record["codigo_documento"], "47161-GU-20261019-12345")

    def test_non_urbanism_gestiona_notice_is_included(self):
        page = '''<tr><td class="class_name"><a href="https://simancas.sedelectronica.es/preview-document/59b9fea7-bf73-4eec-9092-6480bb6bf32f">Bases concurso</a></td>
        <td class="class_folderCode">1830/2026</td><td class="class_folderName">Actividades o Cursos</td>
        <td class="class_boardCategory">Anuncios</td><td class="class_description">V Concurso</td>
        <td class="class_dateFrom">27/11/2026</td></tr>'''
        from municipio.gestiona_board import parse_rows
        [record] = parse_rows(page, "https://simancas.sedelectronica.es/board/")
        self.assertEqual(record["expediente"], "1830/2026")
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["fecha_publicacion"], "2026-11-27")

    def test_shared_reader_follows_all_announcements_pages(self):
        first = '''<tr><td class="class_name"><a href="/preview-document/59b9fea7-bf73-4eec-9092-6480bb6bf32f">Employment notice</a></td>
        <td class="class_folderCode">1/2026</td></tr><a class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '''<tr><td class="class_name"><a href="/preview-document/9198f728-b6fa-4324-a671-32849b547fb6">Market bases</a></td>
        <td class="class_folderCode">2/2026</td></tr>'''

        def fake_fetch(request: urllib.request.Request) -> str:
            return first if request.full_url.endswith("/board/") else second

        result = read_board("https://simancas.sedelectronica.es/board/", fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Employment notice", "Market bases"})


if __name__ == "__main__":
    unittest.main()
