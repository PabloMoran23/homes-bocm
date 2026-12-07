"""Deterministic contract tests for the Villaescusa municipal adapter."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_dateFrom">{date}</td></tr>'''


class VillaescusaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_second_wicket_page(self):
        first_id = "10000000-0000-0000-0000-000000000001"
        second_id = "20000000-0000-0000-0000-000000000002"
        first_page = f'''<table>{_row(first_id, "Bolsa de empleo de auxiliar administrativo", "Empleo Público", "03/11/2026")}</table>
          <div class="more_results" id="pager"><button onclick="wicketAjaxGet('../?page=2')">Mostrar más</button></div>'''
        second_page = f'''<ajax-response><component id="results"><![CDATA[<table>{_row(second_id, "Aprobación inicial del plan especial", "Urbanismo", "04/11/2026")}</table>]]></component></ajax-response>'''
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first_page if len(calls) == 1 else second_page

        result = read_board(
            "https://aytovillaescusa.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {row["titulo"]: row for row in result.anuncios}
        employment = by_title["Bolsa de empleo de auxiliar administrativo"]
        self.assertEqual(employment["categoria"], "Empleo Público")
        self.assertEqual(employment["fecha_publicacion"], "2026-11-03")
        self.assertEqual(employment["url"], f"https://aytovillaescusa.sedelectronica.es/preview-document/{first_id}")
        self.assertIn("Urbanismo", by_title["Aprobación inicial del plan especial"]["categoria"])


if __name__ == "__main__":
    unittest.main()
