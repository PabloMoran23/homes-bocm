from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.a_pastoriza import INE, parse_planning_record
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://apastoriza.sedelectronica.gal/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicación municipal</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class APastorizaAdapterTests(unittest.TestCase):
    def test_planning_record_uses_official_ine_row_and_explicit_approval_date(self):
        page = '''<table><tr><td>27044</td><td>Pastoriza, A</td>
          <td>Plan xeral de ordenación municipal</td><td>2013-08-09</td>
          <td>Planeamento xeral adaptado á LOUG</td></tr></table>'''
        record = parse_planning_record(page)
        self.assertEqual(record["codigo_ine"], INE)
        self.assertEqual(record["fecha_aprob"], "2013-08-09")
        self.assertEqual(record["fecha_publicacion"], None)
        self.assertTrue(record["url_documento"].startswith("https://"))

    def test_board_reader_keeps_non_urbanism_notice_and_paginates(self):
        first = _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Emprego", "Selección de persoal", "02/12/2026")
        first += '''<div class="more_results"><button onclick="wicketAjaxGet('?page=2',null,null)">Mostrar más</button></div>'''
        second = _row("00000000-0000-0000-0000-000000000002", "Aprobación inicial PXOM", "Urbanismo", "Planeamento", "03/12/2026")
        responses = iter((first, second))
        requested: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return next(responses)

        result = read_board(
            "https://apastoriza.sedelectronica.gal/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Convocatoria de empleo", "Aprobación inicial PXOM"])
        self.assertEqual(result.anuncios[0]["categoria"], "Emprego")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")


if __name__ == "__main__":
    unittest.main()
