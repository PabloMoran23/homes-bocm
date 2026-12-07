import unittest

from municipio.adapters.trabada import parse_planning
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://trabada.sedelectronica.gal/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">12/2026</td>
      <td class="class_folderName">Procedemento Xenérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


class TrabadaAdapterTests(unittest.TestCase):
    def test_planning_inventory_has_verified_record_and_document(self):
        html = '''<table><tr><td>27061</td><td>Trabada</td><td>Plan Básico Municipal</td>
        <td>2022-08-05</td><td>Planeamiento general adaptado a la LSG</td></tr></table>'''
        [plan] = parse_planning(html)
        self.assertEqual(plan["codigo_ine"], "27061")
        self.assertEqual(plan["fecha_aprob"], "2022-08-05")
        self.assertTrue(plan["url_documento"].startswith("https://"))

    def test_non_urbanism_notice_and_multiple_pages_are_kept(self):
        first = '''<table>''' + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Emprego Público", "02/12/2026") + '''</table>
        <div class="more_results" id="pager"><button onclick="wicketAjaxGet('/next')">Máis</button></div>'''
        second = '''<ajax-response><component id="table"><![CDATA[<table>''' + _row(
            "00000000-0000-0000-0000-000000000002", "Bando de tráfico", "Anuncios", "01/12/2026"
        ) + '''</table>]]></component></ajax-response>'''
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://trabada.sedelectronica.gal/board", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Emprego Público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(result.anuncios[1]["titulo"], "Bando de tráfico")


if __name__ == "__main__":
    unittest.main()
