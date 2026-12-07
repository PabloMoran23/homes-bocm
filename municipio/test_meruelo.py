"""Deterministic tests for Meruelo planning and notice capture."""
import unittest
from unittest.mock import patch

from municipio.adapters.meruelo import PGOU_URL, MerueloAyuntamientoAdapter, parse_planning_inventory
from municipio.gestiona_board import BoardResult, read_board


class MerueloAdapterTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_documents(self):
        page = '''<a href="/wp-content/uploads/2019/03/5-NORMAS-DE-URBANIZACION.pdf">NORMAS DE URBANIZACIÓN</a>
        <a href="https://example.org/outside.pdf">External</a>'''
        rows = parse_planning_inventory(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "NORMAS DE URBANIZACIÓN")
        self.assertEqual(rows[0]["url"], "https://meruelo.es/wp-content/uploads/2019/03/5-NORMAS-DE-URBANIZACION.pdf")

    def test_non_urbanism_notice_is_not_filtered_and_pagination_is_retained(self):
        pages = [
            {"id": "notice-1", "titulo": "CONVOCATORIA PEONES", "categoria": "Empleo Público"},
            {"id": "notice-2", "titulo": "APROBACIÓN PADRÓN AGUA", "categoria": "Anuncios"},
        ]
        paginated = BoardResult("https://meruelo.sedelectronica.es/board/", pages, clicks=1, truncated=False)
        adapter = MerueloAyuntamientoAdapter("meruelo", {})
        with patch("municipio.adapters.meruelo.read_board", return_value=paginated) as reader:
            result = adapter.read_anuncios("https://meruelo.sedelectronica.es/board/")
        reader.assert_called_once_with("https://meruelo.sedelectronica.es/board/", delay_s=0.4)
        self.assertEqual([row["id"] for row in result.anuncios], ["notice-1", "notice-2"])
        self.assertEqual([row["titulo"] for row in result.anuncios], ["CONVOCATORIA PEONES", "APROBACIÓN PADRÓN AGUA"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_shared_reader_visits_second_page(self):
        first = '''<table><tr><td class="class_name">CONVOCATORIA PEONES</td></tr></table>
        <a id="pager" class="more_results" onclick="wicketAjaxGet('/page/2')">Mostrar más</a>'''
        second = '''<ajax-response><component id="rows">&lt;table&gt;&lt;tr&gt;
        &lt;td class="class_name"&gt;APROBACIÓN PADRÓN AGUA&lt;/td&gt;&lt;/tr&gt;&lt;/table&gt;</component>
        <component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;</component></ajax-response>'''
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://meruelo.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["CONVOCATORIA PEONES", "APROBACIÓN PADRÓN AGUA"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
