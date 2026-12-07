"""Deterministic tests for Larraga's public Gestiona notice board setup."""

from __future__ import annotations

import unittest
from pathlib import Path
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.manifest import load_yaml


ROOT = Path(__file__).resolve().parents[1]
BOARD = "https://larraga.sedelectronica.es/board/"


def _row(doc_id: str, title: str, procedure: str, published: str) -> str:
    return f'''
    <tr>
      <td class="class_name">{title}</td>
      <td class="class_folderCode">EXP-{doc_id[:4]}</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Publicado para conocimiento general</td>
      <td class="class_dateFrom">{published}</td>
      <td><a href="/preview-document/{doc_id}">Documento</a></td>
    </tr>'''


class LarragaManifestTest(unittest.TestCase):
    def test_notice_capture_configuration(self) -> None:
        manifest = load_yaml(ROOT / "data/municipios/larraga/manifest.yaml")
        self.assertEqual(manifest["codigo_ine"], "31142")
        self.assertEqual(manifest["provincia"], "Navarra")
        self.assertEqual(manifest["comunidad_autonoma"], "navarra")
        self.assertEqual(manifest["anuncios"], {"enabled": True, "board_url": BOARD})
        self.assertFalse(manifest["proyectos"]["enabled"])
        self.assertFalse(manifest["licencias"]["enabled"])
        self.assertFalse(manifest["schedule"]["enabled"])
        self.assertFalse(manifest["geocode"]["jitter_missing"])


class LarragaBoardReaderTest(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_reads_next_page(self) -> None:
        doc_one = "11111111-1111-4111-8111-111111111111"
        doc_two = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table><tbody>'
            + _row(doc_one, "LARRAGA E142000-00018-2026", "Recaudación en Vía de Apremio", "27/11/2026")
            + '</tbody></table>'
            '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = '<table><tbody>' + _row(
            doc_two, "Aprobación definitiva del padrón fiscal", "Padrón Fiscal", "22/10/2026"
        ) + "</tbody></table>"
        requests: list[str] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            if len(requests) == 1:
                return first
            return second

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requests, [BOARD, "https://larraga.sedelectronica.es/next-page"])
        notice = next(row for row in result.anuncios if row["documento_id"] == doc_two)
        self.assertEqual(notice["titulo"], "Aprobación definitiva del padrón fiscal")
        self.assertEqual(notice["procedimiento"], "Padrón Fiscal")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-10-22")
        self.assertEqual(notice["url"], f"https://larraga.sedelectronica.es/preview-document/{doc_two}")


if __name__ == "__main__":
    unittest.main()
