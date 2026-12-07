from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.xove import parse_planning_inventory
from municipio.gestiona_board import read_board


class XovePlanningParserTests(unittest.TestCase):
    def test_extracts_only_xove_official_inventory_row(self):
        page = """
        <table><tr><td>27025</td><td>Xove</td>
        <td>Plan xeral de ordenación municipal</td><td>2012-06-12</td>
        <td>Planeamento xeral adaptado á LOUG</td>
        <td><a href="inventario.php?inv=1&amp;idconcello=27025">Inventario</a></td></tr>
        <tr><td>27026</td><td>Outro</td><td>Plan</td><td>2010-01-01</td>
        <td>Estado</td><td><a href="inventario.php">Inventario</a></td></tr></table>
        """
        result = parse_planning_inventory(page)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["codigo_ine"], "27025")
        self.assertEqual(result[0]["fecha_publicacion"], "2012-06-12")
        self.assertEqual(result[0]["url"], "https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27025")


class XoveBoardReaderTests(unittest.TestCase):
    @staticmethod
    def _row(document_id: str, title: str, category: str) -> str:
        return (
            '<tr><td class="class_name">' + title + '</td>'
            '<td class="class_folderCode">EXP-1</td>'
            '<td class="class_folderName">Procedemento xenérico</td>'
            '<td class="class_boardCategory">' + category + '</td>'
            '<td class="class_description">Descripción</td>'
            '<td class="class_dateFrom">05/12/2026</td>'
            '<td><a href="https://xove.sedelectronica.gal/preview-document/' + document_id + '">doc</a></td></tr>'
        )

    def test_non_urbanism_notice_and_multiple_pages(self):
        doc1 = "00000000-0000-0000-0000-000000000001"
        doc2 = "00000000-0000-0000-0000-000000000002"
        first = (
            '<table>' + self._row(doc1, 'BANDO DE FESTAS', 'Bandos') + '</table>'
            '<div class="more_results" id="pager"><a href="/?next=2" onclick="wicketAjaxGet(\'/?next=2\')">Máis</a></div>'
        )
        second = '<ajax-response><component id="rows"><![CDATA[' + self._row(doc2, 'CONVOCATORIA DE EMPREGO', 'Emprego Público') + ']]></component></ajax-response>'
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://xove.sedelectronica.gal/board/",
            fetch=fake_fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(calls), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Bandos")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-05")
        self.assertEqual(result.anuncios[1]["categoria"], "Emprego Público")


if __name__ == "__main__":
    unittest.main()
