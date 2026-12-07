from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.a_merca import parse_planning_inventory
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://amerca.sedelectronica.gal/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">Convocatorias do concello</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicación pública.</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class AMercaNoticeTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        document = _row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "Convocatoria do pleno", "Órganos de goberno", "02/12/2026")
        records = parse_rows(document, "https://amerca.sedelectronica.gal/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria do pleno")
        self.assertEqual(records[0]["categoria"], "Órganos de goberno")
        self.assertEqual(records[0]["procedimiento"], "Convocatorias do concello")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(records[0]["url"], "https://amerca.sedelectronica.gal/preview-document/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")

    def test_shared_reader_follows_more_publications_page(self):
        first = '<table>' + _row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "Convocatoria do pleno", "Órganos de goberno", "02/12/2026") + '</table>' + '''
          <div class="more_results" id="pager"><button onclick="wicketAjaxGet('../?page=2',null,null)">Máis</button></div>'''
        second = '<table>' + _row("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "Anuncio de obras", "Anuncios", "01/12/2026") + '</table>'
        responses = iter((first, '<ajax-response><component id="items"><![CDATA[' + second + ']]></component></ajax-response>'))
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board("https://amerca.sedelectronica.gal/board/", fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual([r["titulo"] for r in result.anuncios], ["Convocatoria do pleno", "Anuncio de obras"])
        self.assertEqual(result.anuncios[0]["categoria"], "Órganos de goberno")
        self.assertEqual(len(requests), 2)

    def test_planning_inventory_requires_and_preserves_explicit_approval_date(self):
        html = '''<table><tr><td>32047</td><td>Merca, A</td><td>Plan xeral de ordenación municipal</td>
          <td>2003-06-30</td><td>Planeamento xeral non adaptado á LOUG</td><td>Inventario</td></tr></table>'''
        record = parse_planning_inventory(html)[0]
        self.assertEqual(record["codigo_ine"], "32047")
        self.assertEqual(record["fecha_aprob"], "2003-06-30")
        self.assertIsNone(record["fecha"])
        self.assertIsNone(record["geometry"])
        with self.assertRaises(ValueError):
            parse_planning_inventory("<table></table>")


if __name__ == "__main__":
    unittest.main()
