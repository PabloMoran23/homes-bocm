"""Deterministic tests for the Soneja official Gestiona notice board."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class SonejaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        row = _row("11111111-1111-4111-8111-111111111111", "Bolsa de empleo", "Empleo Público", "13/11/2026")
        page = '<table class="AdvertisementBoardListPanel">' + row + '</table>'
        result = read_board("https://soneja.sedelectronica.es/board/", fetch=lambda request: page, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-13")
        self.assertEqual(result.anuncios[0]["url"], "https://soneja.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reads_second_page_and_finishes(self):
        first = '''<table class="AdvertisementBoardListPanel">''' + _row(
            "11111111-1111-4111-8111-111111111111", "Bases urbanísticas", "Urbanismo", "01/02/2026"
        ) + '''</table><a class="more_results" id="pager" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '<ajax-response><component id="rows">' + _row(
            "22222222-2222-4222-8222-222222222222", "Aprobación de presupuesto", "Hacienda", "03/02/2026"
        ) + '</component><component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;</component></ajax-response>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://soneja.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Hacienda")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-02-03")


if __name__ == "__main__":
    unittest.main()
