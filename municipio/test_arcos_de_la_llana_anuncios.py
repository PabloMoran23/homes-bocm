"""Deterministic tests for the existing Arcos de la Llana Gestiona announcement board configuration."""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import urllib.request
from unittest.mock import patch

from municipio.adapters.arcos_de_la_llana import ArcosDeLaLlanaAyuntamientoAdapter
from municipio.adapters.registry import load_portal_adapter
from municipio.anuncios_runner import update
from municipio.gestiona_board import read_board
from municipio.manifest import load_manifest, load_yaml


BOARD_URL = "https://arcosdelallana.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, procedure: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://arcosdelallana.sedelectronica.es/preview-document/{doc_id}" title="Descripción de {title}">{title}</a></td>
      <td class="class_folderCode">EXP-{doc_id[:4]}</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">06/12/2026</td>
    </tr>'''


class ArcosGestionaBoardTests(unittest.TestCase):
    def test_reads_all_notices_across_multiple_pages(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = f'''<table><tbody>{_row(first_id, "Aprobación de presupuesto", "Presupuesto", "Elaboración y Aprobación del Presupuesto")}</tbody></table>
        <a class="more_results" onclick="wicketAjaxGet('../?page=2',null,null)">Mostrar más</a>'''
        second = f'''<table><tbody>{_row(second_id, "Acta de pleno", "Órganos de gobierno", "Convocatoria de El Pleno")}</tbody></table>'''
        responses = [first, second]

        def fetch(request: urllib.request.Request) -> str:
            self.assertTrue(request.full_url.startswith("https://arcosdelallana.sedelectronica.es/"))
            return responses.pop(0)

        adapter = load_portal_adapter(load_manifest("arcos-de-la-llana"))
        self.assertIsInstance(adapter, ArcosDeLaLlanaAyuntamientoAdapter)

        def fixture_reader(url, **settings):
            return read_board(url, fetch=fetch, sleep=lambda _: None, **settings)

        with patch("municipio.adapters.arcos_de_la_llana.read_board", side_effect=fixture_reader):
            result = adapter.read_anuncios(BOARD_URL)

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Presupuesto")
        self.assertEqual(result.anuncios[1]["procedimiento"], "Convocatoria de El Pleno")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-06")
        self.assertTrue(result.anuncios[1]["url"].endswith(second_id))

    def test_retains_non_urbanism_notice_without_topic_filtering(self):
        doc_id = "33333333-3333-4333-8333-333333333333"
        page = f'''<table><tbody>{_row(doc_id, "Convocatoria de empleo público", "Anuncios", "Selecciones de Personal")}</tbody></table>'''

        manifest = load_manifest("arcos-de-la-llana")
        raw = load_yaml(manifest.path)
        raw["anuncios"] = {"enabled": True, "lector": "adapter", "board_url": BOARD_URL}

        def fixture_reader(url, **settings):
            return read_board(url, fetch=lambda _request: page, sleep=lambda _: None, **settings)

        with TemporaryDirectory() as output, patch("municipio.anuncios_runner.load_yaml", return_value=raw), patch(
            "municipio.adapters.arcos_de_la_llana.read_board", side_effect=fixture_reader
        ):
            manifest._output_dir = Path(output)
            result = update(manifest)
            rows = [json.loads(line) for line in (Path(output) / "anuncios.jsonl").read_text().splitlines()]

        self.assertEqual(result["rows"], 1)
        self.assertFalse(result["truncated"])
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["municipio_slug"], "arcos-de-la-llana")
        self.assertEqual(rows[0]["clase"], "pendiente")


if __name__ == "__main__":
    unittest.main()
