from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.jarandilla_de_la_vera import JarandillaDeLaVeraAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Avisos generales</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">' + title + '</td>'
        '<td class="class_dateFrom">06/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class JarandillaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_across_paginated_board(self) -> None:
        first_id = "00000000-0000-0000-0000-000000000001"
        second_id = "00000000-0000-0000-0000-000000000002"
        page1 = (
            "<html><table>" + _row(first_id, "Bando sobre horarios", "Anuncios") +
            "</table><a class=\"more_results\" onclick=\"wicketAjaxGet('/next')\">Mostrar más</a></html>"
        )
        page2 = (
            '<ajax-response><component id="results"><![CDATA[<table>' +
            _row(second_id, "Convocatoria de empleo", "Empleo") +
            "</table>]]></component></ajax-response>"
        )
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return page1 if len(calls) == 1 else page2

        result = read_board(
            "https://jarandilladelavera.sedelectronica.es/board/",
            fetch=fetch,
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        by_title = {item["titulo"]: item for item in result.anuncios}
        self.assertEqual(by_title["Bando sobre horarios"]["categoria"], "Anuncios")
        self.assertEqual(by_title["Convocatoria de empleo"]["categoria"], "Empleo")
        self.assertEqual(by_title["Bando sobre horarios"]["fecha_publicacion"], "2026-12-06")

    def test_parses_verified_sitex_plan_fixture(self) -> None:
        html = """
        <h2>INFORMACIÓN GENERAL</h2>
        <table>
          <tr><th>Figura urbanística</th><td>Modificación de las Normas Subsidiarias</td></tr>
          <tr><th>Ámbito territorial</th><td>Jarandilla de la Vera 355</td></tr>
          <tr><th>Estado</th><td>Vigente</td></tr>
        </table>
        <table>
          <tr><th>Referencia</th><td>NNSS.M-033</td></tr>
          <tr><th>Fecha AD</th><td>04/07/2023</td></tr>
        </table>
        <table><tr><th>Fecha del trámite</th><th>Trámite</th></tr>
          <tr><td>24/06/2024</td><td>Publicación en DOE de la aprobación definitiva</td></tr>
        </table>
        """
        (row,) = JarandillaDeLaVeraAyuntamientoAdapter.parse_plan(html)
        self.assertEqual(row["expediente"], "NNSS.M-033")
        self.assertEqual(row["fecha_aprob"], "2023-07-04")
        self.assertEqual(row["fecha_publicacion"], "2024-06-24")
        self.assertIsNone(row["lat"])

    def test_project_index_includes_local_and_shared_territorial_records(self) -> None:
        html = """
        <table>
          <tr id="figura_123"><td>CC/001/2024</td><td>22/04/2024</td>
            <td>NNSS.M-033</td><td>Jarandilla de la Vera</td><td>Vigente</td>
            <td><a href="/SITEX/planeamiento?ptofigura=123">Ver</a></td></tr>
          <tr id="figura_124"><td>CC/002/2024</td><td>22/04/2024</td>
            <td>PT-008.M-003</td><td>Jarandilla de la Vera - Cuacos de Yuste</td><td>En trámite</td>
            <td><a href="/SITEX/planeamiento?ptofigura=124">Ver</a></td></tr>
          <tr id="figura_125"><td>CC/003/2024</td><td>22/04/2024</td>
            <td>NNSS.M-001</td><td>Otro municipio</td><td>Vigente</td>
            <td><a href="/SITEX/planeamiento?ptofigura=125">Ver</a></td></tr>
        </table>
        """
        rows = JarandillaDeLaVeraAyuntamientoAdapter.parse_project_index(html)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["tipo"], "planeamiento_territorial")
        self.assertEqual(rows[0]["fecha_deposito"], "2024-04-22")


if __name__ == "__main__":
    unittest.main()
