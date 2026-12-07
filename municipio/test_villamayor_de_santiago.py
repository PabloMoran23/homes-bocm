from __future__ import annotations

import unittest
from pathlib import Path

from municipio.gestiona_board import parse_rows, read_board
from municipio.manifest import load_yaml


BOARD = "https://villamayordesantiago.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, day: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-{doc_id[:4]}</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{day}/11/2026</td>
    </tr>'''


class VillamayorDeSantiagoTests(unittest.TestCase):
    def test_manifest_configures_all_gestiona_announcements(self):
        manifest = load_yaml(Path("data/municipios/villamayor-de-santiago/manifest.yaml"))
        self.assertEqual(manifest["codigo_ine"], "16249")
        self.assertEqual(manifest["provincia"], "Cuenca")
        self.assertEqual(manifest["comunidad_autonoma"], "castilla-la-mancha")
        self.assertEqual(manifest["anuncios"]["enabled"], True)
        self.assertEqual(manifest["anuncios"]["board_url"], BOARD)
        self.assertNotIn("lector", manifest["anuncios"])
        self.assertFalse(manifest["proyectos"]["enabled"])
        self.assertFalse(manifest["licencias"]["enabled"])
        self.assertFalse(manifest["schedule"]["enabled"])
        self.assertFalse(manifest["geocode"]["jitter_missing"])

    def test_includes_non_urbanism_notice_and_original_metadata(self):
        doc_id = "12345678-1234-1234-1234-123456789abc"
        page = _row(doc_id, "CURSO DE FORMACIÓN PARA DESEMPLEADOS", "Anuncios", "27")
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "CURSO DE FORMACIÓN PARA DESEMPLEADOS")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-27")
        self.assertEqual(rows[0]["url"], "https://villamayordesantiago.sedelectronica.es/preview-document/" + doc_id)
        self.assertTrue(rows[0]["id"].startswith("gestiona-"))

    def test_reads_all_pages_without_subject_filter(self):
        first_id = "11111111-1111-1111-1111-111111111111"
        second_id = "22222222-2222-2222-2222-222222222222"
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row(first_id, "CURSO DE FORMACIÓN PARA DESEMPLEADOS", "Anuncios", "27")
            + '</table><div class="more_results" id="pager1">'
            + '<button onclick="wicketAjaxGet(\'../?page-token=second\')">Mostrar más</button></div>'
        )
        second = (
            '<table class="AdvertisementBoardListPanel">'
            + _row(second_id, "MODIFICACIÓN DE ORDENANZA FISCAL", "Normativa", "26")
            + "</table>"
        )
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {row["titulo"] for row in result.anuncios},
            {"CURSO DE FORMACIÓN PARA DESEMPLEADOS", "MODIFICACIÓN DE ORDENANZA FISCAL"},
        )


if __name__ == "__main__":
    unittest.main()
