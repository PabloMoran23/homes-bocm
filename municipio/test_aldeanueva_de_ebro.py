"""Deterministic contract tests for the Aldeanueva de Ebro Gestiona setup."""

from __future__ import annotations

import unittest
import urllib.request
from pathlib import Path

from municipio.gestiona_board import read_board
from municipio.manifest import load_yaml


ROOT = Path(__file__).resolve().parents[1]
BOARD = "https://aldeanuevadeebro.sedelectronica.es/board/"


def _row(document_id: str, title: str, date: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{document_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Secretaría</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Publicación municipal</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class AldeanuevaDeEbroAdapterTests(unittest.TestCase):
    def test_manifest_configures_all_notice_capture_and_municipal_codes(self) -> None:
        raw = load_yaml(ROOT / "data/municipios/aldeanueva-de-ebro/manifest.yaml")
        self.assertEqual(raw["codigo_ine"], "26008")
        self.assertEqual(raw["provincia"], "La Rioja")
        self.assertEqual(raw["comunidad_autonoma"], "la-rioja")
        self.assertEqual(raw["anuncios"]["enabled"], True)
        self.assertEqual(raw["anuncios"]["board_url"], BOARD)
        self.assertFalse(raw["licencias"]["enabled"])
        self.assertFalse(raw["schedule"]["enabled"])
        self.assertFalse(raw["geocode"]["jitter_missing"])

    def test_pagination_unions_non_urbanism_notices_from_each_page(self) -> None:
        first = (
            '<table><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Convocatoria de pleno", "01/12/2026")
            + '</tbody></table><a class="more_results" '
            'onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = (
            '<table><tbody>'
            + _row("22222222-2222-4222-8222-222222222222", "Aprobación de ordenanza", "30/11/2026")
            + '</tbody></table>'
        )
        visited: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, delay_s=0, fetch=fetch)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {row["titulo"] for row in result.anuncios},
            {"Convocatoria de pleno", "Aprobación de ordenanza"},
        )
        self.assertTrue(all(row["categoria"] == "Anuncios" for row in result.anuncios))
        self.assertEqual(
            {row["fecha_publicacion"] for row in result.anuncios},
            {"2026-12-01", "2026-11-30"},
        )
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
