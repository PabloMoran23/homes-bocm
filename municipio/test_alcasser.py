import unittest
from urllib.request import Request

from municipio.adapters.alcasser import parse_projects
from municipio.gestiona_board import read_board


def row(doc_id, title, category="General", date="02/12/2026"):
    return f'''<tr><td class="class_name"><a href="https://alcasser.sedelectronica.es/preview-document/{doc_id}">{title}</a></td><td class="class_boardCategory">{category}</td><td class="class_dateFrom">{date}</td></tr>'''


class AlcasserAdapterTests(unittest.TestCase):
    def test_planning_inventory_has_public_document_and_no_inferred_dates(self):
        page = '''<h2>Área de Urbanismo</h2><p>Plan general de ordenación urbana</p>
        <a href="/files/ordenacion_estructural.pdf">Ordenación estructural</a>
        <a href="/files/Normas_Urbanisticas.pdf">Normas Urbanísticas</a>'''
        records = parse_projects(page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["codigo_ine"], "46015")
        self.assertNotIn("fecha", records[0])
        self.assertEqual(len(records[0]["documentos"]), 2)

    def test_non_urbanism_notice_is_kept_and_multiple_pages_are_read(self):
        first = row("11111111-1111-1111-1111-111111111111", "Bases selección personal taller de empleo", "Empleo") + '''
        <div class="more_results" id="pager"><a href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a></div>'''
        second_row = row("22222222-2222-2222-2222-222222222222", "Bando de tráfico", "Bandos")
        second = '<ajax-response><component id="pager"><![CDATA[' + second_row + '<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        calls = []
        def fetch(request: Request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second
        result = read_board("https://alcasser.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(any("taller de empleo" in item["titulo"].lower() and item["categoria"] == "Empleo" for item in result.anuncios))
        self.assertEqual(calls, ["https://alcasser.sedelectronica.es/board/", "https://alcasser.sedelectronica.es/next"])


if __name__ == "__main__":
    unittest.main()
