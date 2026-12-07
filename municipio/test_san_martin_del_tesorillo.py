import unittest
from urllib.request import Request

from municipio.adapters.san_martin_del_tesorillo import SanMartinDelTesorilloAdapter
from municipio.gestiona_board import read_board

BOARD = "https://sanmartindeltesorillo.sedelectronica.es/board/"


def row(title, doc, category="General"):
    return (f'<tr><td class="class_name">{title}</td><td class="class_folderCode">EXP-1</td>'
            f'<td class="class_boardCategory">{category}</td><td><a href="/preview-document/{doc}">Ver</a></td></tr>')


class SanMartinDelTesorilloTests(unittest.TestCase):
    def test_planning_parser_preserves_official_docs_and_no_invented_dates(self):
        page = '''<html><body><h1>Planeamiento urbanístico</h1><p>PBOM de San Martín del Tesorillo</p>
        <a href="/export/sites/default/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/san-martin-del-tesorillo/documentos/guia.pdf">Guía PBOM</a></body></html>'''
        (record,) = SanMartinDelTesorilloAdapter.parse_planning(page)
        self.assertEqual(record["fecha_publicacion"], None)
        self.assertEqual(record["documentos"][0]["url"], "https://www.dipucadiz.es/export/sites/default/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/san-martin-del-tesorillo/documentos/guia.pdf")
        self.assertFalse(record["publication_ready"])

    def test_non_urbanism_notice_is_kept(self):
        page = row("ANUNCIO DE PROPUESTA DE NOMBRAMIENTO", "11111111-1111-4111-8111-111111111111", "Empleo")
        records = __import__("municipio.gestiona_board", fromlist=["parse_rows"]).parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        self.assertIn("NOMBRAMIENTO", records[0]["titulo"])
        self.assertEqual(records[0]["categoria"], "Empleo")

    def test_shared_gestiona_reader_follows_next_page(self):
        first = '<div id="pager">' + row("Notice one", "11111111-1111-4111-8111-111111111111") + '<a class="more_results" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a></div>'
        second = row("Notice two", "22222222-2222-4222-8222-222222222222")
        calls = []
        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            if len(calls) == 1:
                return first
            return '<ajax-response><component id="pager"><![CDATA[<div id="pager">' + second + '<div id="pager" style="display:none"></div></div>]]></component></ajax-response>'
        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(calls, [BOARD, "https://sanmartindeltesorillo.sedelectronica.es/next"])


if __name__ == "__main__":
    unittest.main()
