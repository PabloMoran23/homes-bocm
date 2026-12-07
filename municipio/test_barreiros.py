"""Deterministic tests for Barreiros' Gestiona board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.manifest import load_yaml


BOARD = "https://barreiros.sedelectronica.es/board/"
ID1 = "aeacc761-d0b6-4102-a8c5-52cb24c480d9"
ID2 = "06b11402-6661-45dc-95fa-c21c9e4b276a"


def row(doc_id: str, title: str, category: str, procedure: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">{doc_id[:8]}</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Public notice description</td>
    <td class="class_dateFrom">05/11/2026</td>
    <td><a href="https://barreiros.sedelectronica.es/preview-document/{doc_id}">view</a></td></tr>'''


class BarreirosBoardTests(unittest.TestCase):
    def test_manifest_uses_shared_gestiona_board_and_required_flags(self):
        manifest = load_yaml(__import__("pathlib").Path(__file__).parents[1] / "data/municipios/barreiros/manifest.yaml")
        self.assertEqual(manifest["codigo_ine"], "27005")
        self.assertEqual(manifest["provincia"], "Lugo")
        self.assertEqual(manifest["comunidad_autonoma"], "galicia")
        self.assertEqual(manifest["anuncios"], {"enabled": True, "board_url": BOARD})
        self.assertFalse(manifest["licencias"]["enabled"])
        self.assertFalse(manifest["schedule"]["enabled"])
        self.assertFalse(manifest["geocode"]["jitter_missing"])
        self.assertFalse(manifest["proyectos"]["enabled"])

    def test_reader_keeps_non_urbanism_notice_and_reads_next_page(self):
        # Employment is intentionally included: the official board is not
        # restricted to urbanism notices or selected keywords/categories.
        first = (
            '<div class="AdvertisementBoardListPanel"><table>'
            + row(ID1, "BOLSA DE EMPREGO DE SOCORRISTAS", "Emprego", "Selección de persoal")
            + '</table><a class="more_results" id="pager" href="#" '
              'onclick="wicketAjaxGet(\'/next-page\')">Mostrar máis</a></div>'
        )
        second = '<div class="AdvertisementBoardListPanel"><table>' + row(
            ID2, "ANUNCIO DE INFORMACIÓN PÚBLICA", "Anuncios", "Procedemento Xenérico"
        ) + "</table></div>"
        requests: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {item["titulo"]: item for item in result.anuncios}
        employment = by_title["BOLSA DE EMPREGO DE SOCORRISTAS"]
        self.assertEqual(employment["categoria"], "Emprego")
        self.assertEqual(employment["procedimiento"], "Selección de persoal")
        self.assertEqual(employment["fecha_publicacion"], "2026-11-05")
        self.assertTrue(employment["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
