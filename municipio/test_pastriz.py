"""Deterministic contract tests for the Pastriz Gestiona board configuration."""
from __future__ import annotations

import unittest
from pathlib import Path
from urllib.parse import urlparse

from municipio.gestiona_board import parse_rows, read_board
from municipio.manifest import load_yaml


ROOT = Path(__file__).resolve().parents[1]
BOARD = "https://pastriz.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://pastriz.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-{doc_id[:4]}</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicación municipal</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class PastrizBoardTests(unittest.TestCase):
    def test_manifest_uses_shared_gestiona_reader(self):
        raw = load_yaml(ROOT / "data/municipios/pastriz/manifest.yaml")
        self.assertEqual(raw["codigo_ine"], "50203")
        self.assertEqual(raw["portal"]["adapter"], "municipio.adapters.pastriz:PastrizAyuntamientoAdapter")
        self.assertEqual(raw["anuncios"], {"enabled": True, "board_url": BOARD})
        self.assertNotEqual(raw["anuncios"].get("lector"), "adapter")
        self.assertFalse(raw["proyectos"]["enabled"])
        self.assertFalse(raw["licencias"]["enabled"])
        self.assertFalse(raw["schedule"]["enabled"])
        self.assertFalse(raw["geocode"]["jitter_missing"])

    def test_non_urbanism_notice_is_preserved(self):
        html = _row("11111111-1111-4111-8111-111111111111", "Aprobación padrón fiscal gimnasio", "Anuncios", "Tributos", "04/12/2026")
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        notice = rows[0]
        self.assertEqual(notice["titulo"], "Aprobación padrón fiscal gimnasio")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Tributos")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(urlparse(notice["url"]).scheme, "https")

    def test_shared_reader_follows_next_page_and_unions_all_notices(self):
        page_one = _row("11111111-1111-4111-8111-111111111111", "Aprobación padrón fiscal gimnasio", "Anuncios", "Tributos", "04/12/2026") + '''
        <a class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        page_two = _row("22222222-2222-4222-8222-222222222222", "Borrador acta de pleno", "Órganos de gobierno", "Convocatoria de El Pleno", "02/12/2026")
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return page_one if len(calls) == 1 else page_two

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[1]["categoria"], "Órganos de gobierno")
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)
        self.assertEqual(calls, [BOARD, "https://pastriz.sedelectronica.es/next"])


if __name__ == "__main__":
    unittest.main()
