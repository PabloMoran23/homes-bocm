from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.valle_de_abdalajis import ValleDeAbdalajisAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://valledeabdalajis.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicación municipal</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class ValleDeAbdalajisAdapterTests(unittest.TestCase):
    BOARD = "https://valledeabdalajis.sedelectronica.es/board/"

    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self) -> None:
        page = """<table class="AdvertisementBoardListPanel"><tbody>""" + _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo público",
            "Empleo Público",
            "Selecciones de Personal",
            "04/12/2026",
        ) + "</tbody></table>"
        from municipio.gestiona_board import parse_rows

        records = parse_rows(page, self.BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Empleo Público")
        self.assertEqual(records[0]["procedimiento"], "Selecciones de Personal")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(records[0]["url"].startswith("https://"))

    def test_shared_reader_follows_additional_page(self) -> None:
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("11111111-1111-4111-8111-111111111111", "Ordenanza", "Normativa", "Ordenanzas", "01/12/2026")
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'../?page=2\')">Más</a>'
        )
        second = (
            '<ajax-response>'
            + _row("22222222-2222-4222-8222-222222222222", "Subvenciones deportivas", "Subvenciones", "Ayudas", "02/12/2026")
            + '</ajax-response>'
        )

        def fake_fetch(request: Request) -> str:
            return first if request.full_url == self.BOARD else second

        result = read_board(self.BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Ordenanza", "Subvenciones deportivas"])

    def test_planning_page_produces_dedicated_project(self) -> None:
        page = """<html><head><title>VALLE DE ABDALAJIS - Plan Básico de Ordenación Municipal</title></head>
        <main><h1>PBOM Valle de Abdalajís</h1><p>Información urbanística pública.</p>
        <a href="docs/plan.pdf">Descargar PDF</a></main></html>"""
        rows = ValleDeAbdalajisAdapter.parse_planning_page(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["tipo"], "planeamiento_urbanistico")
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://idemap.es/pbom/php/municipio/docs/plan.pdf")


if __name__ == "__main__":
    unittest.main()
