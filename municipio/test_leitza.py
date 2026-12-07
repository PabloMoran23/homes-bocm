"""Deterministic checks for Leitza's shared Gestiona board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import board_url_for, read_board
from municipio.manifest import load_yaml


def _row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
      <td class="class_folderCode">{doc_id}</td>
      <td class="class_folderName">Prozedura Orokorra</td>
      <td class="class_boardCategory">Iragarkiak</td>
      <td class="class_description">Test notice</td>
      <td class="class_dateFrom">01/12/2026</td>
      <td><a href="https://leitza.egoitzaelektronikoa.eus/preview-document/{doc_id}">Open</a></td></tr>'''


class LeitzaAdapterTests(unittest.TestCase):
    def test_manifest_configures_all_public_gestiona_notices(self):
        raw = load_yaml(__import__("pathlib").Path(__file__).parents[1] / "data/municipios/leitza/manifest.yaml")
        self.assertEqual(raw["codigo_ine"], "31149")
        self.assertEqual(raw["provincia"], "Navarra")
        self.assertEqual(raw["comunidad_autonoma"], "navarra")
        self.assertTrue(raw["anuncios"]["enabled"])
        self.assertEqual(board_url_for(raw), "https://leitza.egoitzaelektronikoa.eus/board/")
        self.assertTrue(raw["portal"]["config"]["insecure_ssl"])

    def test_shared_reader_keeps_non_urbanism_notice_and_pages(self):
        first = _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo público")
        second = _row("00000000-0000-0000-0000-000000000002", "Aprobación de planeamiento")
        first_page = f'''<table>{first}</table>
          <div id="pager"><a class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a></div>'''
        final_page = ("<ajax-response><component id=\"pager\"><![CDATA["
                      '<div id="pager" style="display:none"></div>'
                      "]]></component><component id=\"rows\"><![CDATA[<table>"
                      + second + "</table>]]></component></ajax-response>")
        responses = [first_page, final_page]
        requested: list[str] = []

        def fake_fetch(request: Request) -> str:
            requested.append(request.full_url)
            return responses.pop(0)

        result = read_board(
            "https://leitza.egoitzaelektronikoa.eus/board/",
            fetch=fake_fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(result.anuncios[0]["categoria"], "Iragarkiak")
        self.assertEqual(result.anuncios[0]["procedimiento"], "Prozedura Orokorra")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(len(requested), 2)


if __name__ == "__main__":
    unittest.main()
