"""Deterministic parser and pagination checks for the official Gestiona board."""

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://beniparrell.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
<td class="class_folderCode">EXP-1</td>
<td class="class_folderName">Procedimiento Genérico</td>
<td class="class_boardCategory">{category}</td>
<td class="class_description">Descripción fuente</td>
<td class="class_dateFrom">{date}</td>
<td><a href="/preview-document/{doc_id}">documento</a></td></tr>'''


class BeniparrellBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        html = row(
            "8c41d178-36af-4a57-8214-bbda7c2d1987",
            "Convocatoria de empleo de auxiliar administrativo",
            "Empleo Público",
            "03/12/2026",
        )
        result = parse_rows(html, BOARD)
        self.assertEqual(len(result), 1)
        notice = result[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo de auxiliar administrativo")
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_reads_all_pages_and_deduplicates(self):
        doc1 = "8c41d178-36af-4a57-8214-bbda7c2d1987"
        doc2 = "f3a5ba55-4da9-40ba-9de9-34171c13a2f1"
        first = f'''<table>{row(doc1, "Bando de información pública", "Anuncios", "03/12/2026")}</table>
<div id="pager"><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a></div>'''
        second = f'''<ajax-response><component id="results"><![CDATA[
<table>{row(doc2, "Subvenciones para asociaciones", "Subvenciones", "01/12/2026")}</table>
]]></component></ajax-response>'''
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {item["categoria"] for item in result.anuncios}, {"Anuncios", "Subvenciones"}
        )


if __name__ == "__main__":
    unittest.main()
