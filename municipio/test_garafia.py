"""Deterministic tests for Garafía's SITCAN inventory and Gestiona board."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.garafia import DATASET_PAGE, parse_dataset
from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str, published: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento original</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


class GarafiaBoardTests(unittest.TestCase):
    def test_reads_more_page_and_keeps_employment_notice(self):
        board_url = "https://garafia.sedelectronica.es/board/"
        first = f'''
        <table class="AdvertisementBoardListPanel">
          {_row("00000000-0000-0000-0000-000000000001", "ANUNCIO DE EMPLEO: AUXILIAR", "Empleo Público", "04/12/2026")}
        </table>
        <div class="more_results" id="id1c"><button onclick="wicketAjaxGet('../?x=next',null,null)">Mostrar más</button></div>'''
        second = (
            '<ajax-response>'
            '<component id="id11"><![CDATA['
            + _row("00000000-0000-0000-0000-000000000002", "BANDO DE CIERRE DE VÍA", "Anuncios", "03/12/2026")
            + ']]></component>'
            '<component id="id1c"><![CDATA[<div id="id1c" style="display:none"></div>]]></component>'
            '</ajax-response>'
        )
        responses = [first, second]
        requested = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return responses.pop(0)

        result = read_board(board_url, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {row["titulo"]: row for row in result.anuncios}
        self.assertIn("ANUNCIO DE EMPLEO: AUXILIAR", by_title)
        self.assertEqual(by_title["ANUNCIO DE EMPLEO: AUXILIAR"]["categoria"], "Empleo Público")
        self.assertEqual(by_title["ANUNCIO DE EMPLEO: AUXILIAR"]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(all(row["url"].startswith("https://") for row in result.anuncios))


class GarafiaPlanningTests(unittest.TestCase):
    def test_normalizes_and_deduplicates_formats_for_one_plan(self):
        payload = {
            "success": True,
            "result": {
                "name": "planeamiento-urbanistico-de-garafia",
                "resources": [
                    {
                        "name": "Aprobación definitiva del Plan General de Garafía",
                        "format": "PDF",
                        "description": "Publicada el 06/05/2019 en BOC y el 07/06/2019 en BOP",
                        "url": "https://www.idecanarias.es/resources/pgo.pdf",
                    },
                    {
                        "name": "Aprobación definitiva del Plan General de Garafía",
                        "format": "HTML",
                        "description": "Consulta del planeamiento",
                        "url": "https://geobdp.grafcan.es/core/documentos/1/",
                    },
                ],
            },
        }

        rows = parse_dataset(payload)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "38016")
        self.assertEqual(rows[0]["fecha_publicacion"], "2019-05-06")
        self.assertEqual(rows[0]["fechas_publicacion"], ["2019-05-06", "2019-06-07"])
        self.assertEqual(rows[0]["url"], "https://www.idecanarias.es/resources/pgo.pdf")
        self.assertEqual(rows[0]["source_url"], DATASET_PAGE)
        self.assertEqual(len(rows[0]["documentos"]), 2)


if __name__ == "__main__":
    unittest.main()
