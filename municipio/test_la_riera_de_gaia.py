"""Deterministic tests for La Riera de Gaià's public source parsers."""
from pathlib import Path
import tempfile
import unittest
from urllib.request import Request

from municipio.adapters.la_riera_de_gaia import parse_projects
from municipio.gestiona_board import read_board


PLANNING_PAGE = """
<html><body><h1>Urbanisme</h1><h2>POUM</h2>
<p>Pla d'ordenació urbanística municipal</p>
<p>Núm. expedient: 2007/026337/T</p>
<p>Data aprovació: 09/07/2008</p><p>Data publicació: 11/02/2009</p>
<p>DOGC 5316 11/02/2009</p>
<a href="https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=188508&amp;downloadType=1&amp;idioma=ca">RPUC</a>
</body></html>
"""


def notice(doc_id: str, title: str, procedure: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://board.example/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">12/2026</td><td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Publicació municipal</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class PlanningParserTests(unittest.TestCase):
    def test_explicit_municipal_poum_fields(self):
        rows = parse_projects(PLANNING_PAGE)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["codigo_ine"], "43126")
        self.assertEqual(row["expediente"], "2007/026337/T")
        self.assertEqual(row["fecha_aprob"], "2008-07-09")
        self.assertEqual(row["fecha_publicacion"], "2009-02-11")
        self.assertIn("documentId=188508", row["url_documento"])

    def test_missing_plan_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_projects("<html><body>Urbanisme</body></html>")


class GestionaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_and_second_page_are_kept(self):
        more_url = "../?page-token=second"
        first = '<html><table>' + notice(
            "00000000-0000-0000-0000-000000000001", "Padró fiscal cementiri 2026",
            "Padró Fiscal", "Anuncis", "18/11/2026",
        ) + '</table><a class="more_results" onclick="wicketAjaxGet(\'../?page-token=second\')">Veure\'n més</a></html>'
        second = '<html><table>' + notice(
            "00000000-0000-0000-0000-000000000002", "Contractació d'obres",
            "Contractacions", "Anuncis", "19/11/2026",
        ) + '</table></html>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://board.example/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Padró fiscal cementiri 2026", "Contractació d'obres"})
        self.assertIn("Padró Fiscal", {row["procedimiento"] for row in result.anuncios})


if __name__ == "__main__":
    unittest.main()
