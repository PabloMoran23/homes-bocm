from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.aldeadavila_de_la_ribera import parse_municipal_mirror, parse_planning
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, procedure: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">{doc_id}</td><td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Public notice</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class AldeadavilaAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = _row("11111111-1111-1111-1111-111111111111", "Bolsa de empleo temporal", "Empleo público", "03/11/2026")
        rows = parse_rows(page, "https://aldeadaviladelaribera.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bolsa de empleo temporal")
        self.assertEqual(rows[0]["procedimiento"], "Empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-03")

    def test_gestiona_pagination_collects_all_pages(self):
        first = '''<table>''' + _row("11111111-1111-1111-1111-111111111111", "Bolsa de empleo", "Empleo público", "03/11/2026") + '''</table>
        <a class="more_results" href="#" onclick="wicketAjaxGet('/wicket/page2', null);">Mostrar más</a>'''
        second_row = _row("22222222-2222-2222-2222-222222222222", "Aprobación de ordenanza", "Disposiciones Normativas", "04/11/2026")
        second = '<ajax-response><component id="id11"><![CDATA[<table>' + second_row + '</table>]]></component></ajax-response>'
        requests = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board("https://aldeadaviladelaribera.sedelectronica.es/board/", fetch=fake_fetch, sleep=lambda _delay: None, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bolsa de empleo", "Aprobación de ordenanza"})

    def test_diputacion_explicit_empty_is_complete(self):
        page = "<h4>Anuncios del municipio</h4>No se dispone de anuncios para este municipio"
        self.assertEqual(parse_municipal_mirror(page), [])

    def test_siucyl_planning_rows_keep_documented_dates(self):
        page = '''<h2>Código INE: <span>37014</span></h2><table><tr>
        <td>PU</td><td>NUM</td><td><a onclick="doGoBoletin('123','37014-PU-20200113-123')">13/01/2020</a></td>
        <td>26/11/2008</td><td>Corrección de error material de las NUM</td>
        <td><a href="/PlanPublica/openDocuIndice.do?cDocId=123">PDF</a></td></tr></table>'''
        records = parse_planning(page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fecha_publicacion"], "2020-01-13")
        self.assertEqual(records[0]["fecha_acuerdo"], "2008-11-26")
        self.assertIn("cDocId=123", records[0]["url_documento"])


if __name__ == "__main__":
    unittest.main()
