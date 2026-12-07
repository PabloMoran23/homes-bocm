"""Deterministic tests for Calzada de Calatrava's municipal adapter."""
from __future__ import annotations

import unittest
from pathlib import Path

from municipio.adapters.calzada_de_calatrava import CalzadaDeCalatravaAdapter
from municipio.gestiona_board import parse_rows, read_board
from municipio.manifest import load_yaml


BOARD = "https://calzadadecalatrava.sedelectronica.es/board/"


class CalzadaDeCalatravaTests(unittest.TestCase):
    def test_manifest_configures_all_public_gestiona_notices(self):
        path = Path(__file__).parents[1] / "data/municipios/calzada-de-calatrava/manifest.yaml"
        manifest = load_yaml(path)
        self.assertEqual(manifest["codigo_ine"], "13027")
        self.assertEqual(manifest["provincia"], "Ciudad Real")
        self.assertEqual(manifest["portal"]["adapter"], "municipio.adapters.calzada_de_calatrava:CalzadaDeCalatravaAdapter")
        self.assertTrue(manifest["anuncios"]["enabled"])
        self.assertEqual(manifest["anuncios"]["board_url"], BOARD)
        self.assertFalse(manifest["proyectos"]["enabled"])
        self.assertFalse(manifest["licencias"]["enabled"])
        self.assertFalse(manifest["schedule"]["enabled"])
        self.assertFalse(manifest["geocode"]["jitter_missing"])

    def test_parses_non_urbanism_notice_and_original_metadata(self):
        page = '''<table><tr><td class="class_name">Anuncio lista</td>
        <td class="class_folderCode">99/2026</td><td class="class_folderName">Selecciones de Personal</td>
        <td class="class_boardCategory">Empleo Público</td><td class="class_description">Lista admitidos</td>
        <td class="class_dateFrom">04/12/2026</td>
        <td><a href="/preview-document/123e4567-e89b-12d3-a456-426614174000">Ver</a></td></tr></table>'''
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["categoria"], "Empleo Público")
        self.assertEqual(row["procedimiento"], "Selecciones de Personal")
        self.assertEqual(row["fecha_publicacion"], "2026-12-04")
        self.assertEqual(row["url"], "https://calzadadecalatrava.sedelectronica.es/preview-document/123e4567-e89b-12d3-a456-426614174000")

    def test_shared_reader_walks_multiple_pages(self):
        first = '''<table><tr><td class="class_name">Primero</td>
        <td class="class_folderCode">1/2026</td><td class="class_dateFrom">01/12/2026</td>
        <td><a href="/preview-document/123e4567-e89b-12d3-a456-426614174001">Ver</a></td></tr></table>
        <a class="more_results" id="more" href="/next" wicketAjaxGet('/next')>Mostrar más</a>'''
        second = '''<ajax-response><component id="rows"><![CDATA[<table><tr><td class="class_name">Segundo</td>
        <td class="class_folderCode">2/2026</td><td class="class_dateFrom">02/12/2026</td>
        <td><a href="/preview-document/123e4567-e89b-12d3-a456-426614174002">Ver</a></td></tr></table>]]></component>
        <component id="more"><![CDATA[<div id="more" style="display:none"></div>]]></component></ajax-response>'''
        pages = iter((first, second))
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return next(pages)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Primero", "Segundo"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
