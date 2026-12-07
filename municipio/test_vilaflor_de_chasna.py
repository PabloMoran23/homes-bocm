"""Deterministic tests for Vilaflor's Gestiona notice board configuration."""
from __future__ import annotations

import unittest
from pathlib import Path
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board
from municipio.manifest import load_yaml


BOARD = "https://vilaflordechasna.sedelectronica.es/board/"


def _row(doc: str, title: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td><td><a href="/preview-document/{doc}">Ver</a></td>
    <td class="class_description">Aviso municipal</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class VilaflorDeChasnaTests(unittest.TestCase):
    def test_manifest_uses_official_shared_gestione_board(self):
        manifest = load_yaml(Path(__file__).parents[1] / "data/municipios/vilaflor-de-chasna/manifest.yaml")
        self.assertEqual(manifest["codigo_ine"], "38052")
        self.assertEqual(manifest["provincia"], "Santa Cruz de Tenerife")
        self.assertEqual(manifest["comunidad_autonoma"], "canarias")
        self.assertEqual(manifest["anuncios"], {"enabled": True, "board_url": BOARD})
        self.assertFalse(manifest["proyectos"]["enabled"])
        self.assertFalse(manifest["licencias"]["enabled"])
        self.assertFalse(manifest["schedule"]["enabled"])
        self.assertFalse(manifest["geocode"]["jitter_missing"])

    def test_non_urbanism_notice_preserves_original_details(self):
        page = _row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "BANDO MERCADO DE INVIERNO", "02/12/2026")
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO MERCADO DE INVIERNO")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["url"], "https://vilaflordechasna.sedelectronica.es/preview-document/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")

    def test_reader_visits_all_exposed_pages_and_deduplicates(self):
        first = _row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "BANDO", "02/12/2026") + '''
        <a class="more_results" href="/next-1" onclick="wicketAjaxGet('/next-1')">Mostrar más</a>'''
        second = _row("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "BASES DE EMPLEO", "01/12/2026") + '''
        <a class="more_results" href="/next-2" onclick="wicketAjaxGet('/next-2')">Mostrar más</a>'''
        terminal = _row("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "BASES DE EMPLEO", "01/12/2026")
        pages = {BOARD: first, "https://vilaflordechasna.sedelectronica.es/next-1": second,
                 "https://vilaflordechasna.sedelectronica.es/next-2": terminal}
        visited = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return pages[request.full_url]

        result = read_board(BOARD, fetch=fetch, delay_s=0, max_clicks=5, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(len(visited), 3)
        self.assertTrue(result.truncated)  # Final AJAX reply does not prove the pager was hidden.


if __name__ == "__main__":
    unittest.main()
