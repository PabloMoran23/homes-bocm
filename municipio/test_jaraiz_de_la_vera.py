import tempfile
import unittest
from pathlib import Path
from urllib.request import Request

from municipio.adapters.jaraiz_de_la_vera import parse_planning
from municipio.gestiona_board import parse_rows, read_board


class JaraizAdapterTests(unittest.TestCase):
    def test_planning_record_keeps_official_documents_and_no_inferred_dates(self):
        html = """
        <h1>Refundido vigente de la figura PGM</h1><p>Jaraíz de la Vera</p>
        <p>Fecha de actualización 16/09/2026</p>
        <a href="/SITEX/downloads/archivos/normativa.pdf">Normativa refundida (PDF)</a>
        <a href="/SITEX/downloads/archivos/plano.webp">Hoja nº 1.webp</a>
        """
        row = parse_planning(html)[0]
        self.assertEqual(row["codigo_ine"], "10104")
        self.assertIsNone(row["fecha_publicacion"])
        self.assertEqual(row["fecha_actualizacion"], "2026-09-16")
        self.assertEqual(len(row["documentos"]), 2)
        self.assertTrue(all(item["url"].startswith("https://sitex.juntaex.es/") for item in row["documentos"]))

    def test_non_urbanism_notice_is_parsed_without_category_filter(self):
        page = '''<table><tr><td class="class_name">Anuncio de empleo</td>
        <td class="class_folderCode">12/2026</td><td class="class_boardCategory">Empleo Público</td>
        <td class="class_dateFrom">04/12/2026</td></tr></table>'''
        rows = parse_rows(page, "https://jaraizdelavera.sedelectronica.es/board/")
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")

    def test_shared_reader_follows_multiple_pages(self):
        board = "https://jaraizdelavera.sedelectronica.es/board/"
        first = '''<table><tr><td class="class_name">Aviso 1</td></tr></table>
        <div class="more_results" id="pager"><button onclick="wicketAjaxGet('/page2')">Más</button></div>'''
        page2 = '''<ajax-response><component id="rows"><![CDATA[<table>
        <tr><td class="class_name">Aviso 2</td></tr></table>
        <div class="more_results" id="pager"><button onclick="wicketAjaxGet('/page3')">Más</button></div>]]></component>
        <component id="pager"><![CDATA[<div id="pager"></div>]]></component></ajax-response>'''
        page3 = '''<ajax-response><component id="rows"><![CDATA[<table>
        <tr><td class="class_name">Aviso 3</td></tr></table>]]></component>
        <component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'''
        replies = iter((first, page2, page3))
        seen = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return next(replies)

        result = read_board(board, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Aviso 1", "Aviso 2", "Aviso 3"])
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(seen), 3)


if __name__ == "__main__":
    unittest.main()
