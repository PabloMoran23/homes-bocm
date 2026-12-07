"""Deterministic coverage for the Xeresa Gestiona notice board configuration."""
from __future__ import annotations

import unittest
from pathlib import Path

from municipio.gestiona_board import parse_rows, read_board
from municipio.manifest import load_yaml


BOARD = "https://xeresa.sedelectronica.es/board/"


def _row(doc_id: str, title: str, description: str, published: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Procediment Genèric</td>'
        '<td class="class_boardCategory">Edictes</td>'
        f'<td class="class_description">{description}</td>'
        f'<td class="class_dateFrom">{published}</td></tr>'
    )


class XeresaBoardTests(unittest.TestCase):
    def test_manifest_uses_official_gestiona_board_and_required_flags(self):
        manifest = load_yaml(Path(__file__).resolve().parents[1] / "data/municipios/xeresa/manifest.yaml")
        self.assertEqual(manifest["codigo_ine"], "46146")
        self.assertEqual(manifest["provincia"], "Valencia")
        self.assertEqual(manifest["comunidad_autonoma"], "comunidad-valenciana")
        self.assertEqual(manifest["anuncios"]["board_url"], BOARD)
        self.assertTrue(manifest["anuncios"]["enabled"])
        self.assertFalse(manifest["licencias"]["enabled"])
        self.assertFalse(manifest["schedule"]["enabled"])
        self.assertFalse(manifest["geocode"]["jitter_missing"])

    def test_parses_non_urbanism_notice_with_source_metadata(self):
        page = _row(
            "11111111-1111-4111-8111-111111111111",
            "Calendari fiscal",
            "Calendari per al cobrament de rebuts",
            "20/01/2026",
        )
        (notice,) = parse_rows(page, BOARD)
        self.assertEqual(notice["titulo"], "Calendari fiscal")
        self.assertEqual(notice["categoria"], "Edictes")
        self.assertEqual(notice["fecha_publicacion"], "2026-01-20")
        self.assertEqual(notice["expediente"], "EXP/1")
        self.assertTrue(notice["url"].startswith("https://xeresa.sedelectronica.es/preview-document/"))

    def test_reads_all_pages_when_board_uses_more_results(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table><tbody>' + _row(first_id, "Bando de fiestas", "Aviso municipal", "01/02/2026")
            + '</tbody></table><a class="more_results" '
            "onclick=\"wicketAjaxGet('/next-page')\">Mostrar más</a>"
        )
        second = (
            "<ajax-response><component id=\"rows\"><![CDATA["
            + _row(second_id, "Subvenciones deportivas", "Convocatoria general", "02/02/2026")
            + "]]></component></ajax-response>"
        )
        visited: list[str] = []

        def fetch(request):
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, [BOARD, "https://xeresa.sedelectronica.es/next-page"])


if __name__ == "__main__":
    unittest.main()
