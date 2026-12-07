import unittest
from urllib.request import Request

from municipio.adapters.mansilla_de_las_mulas import parse_planning_inventory
from municipio.gestiona_board import read_board


BOARD = "https://ayto-mansilla.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-2026</td><td class="class_folderName">Convocatoria</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Aviso publicado</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class MansillaAdapterTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_dates_and_document_identity(self):
        page = '''<h1>MANSILLA DE LAS MULAS</h1><p>Código INE: 24094</p>
        <table><tr><td>PU</td><td>NUM</td><td>04/07/2024</td><td>21/03/2024</td>
        <td>MODIFICACIÓN Nº 3 DE LAS NUM</td><td><a href="/PlanPublica/ldoc_files.do?cDocId=299987">files</a></td></tr></table>'''
        records = parse_planning_inventory(page, "https://servicios.jcyl.es/PlanPublica/result")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], "plau-mansilla-299987")
        self.assertEqual(records[0]["fecha_publicacion"], "2024-07-04")
        self.assertEqual(records[0]["fecha_acuerdo"], "2024-03-21")
        self.assertEqual(records[0]["url"], "https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId=299987")

    def test_board_reads_non_urbanism_notice_across_pages(self):
        first_row = _row("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", "Aprobación del presupuesto municipal", "Hacienda", "03/12/2026")
        second_row = _row("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb", "Bases de la convocatoria de empleo", "Empleo", "04/12/2026")
        first = f'''<table><tr><td class="class_name"></td></tr>{first_row}</table>
        <a id="pager" class="more_results" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = ('<ajax-response>'
                  f'<component id="results"><![CDATA[{second_row}]]></component>'
                  '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
                  '</ajax-response>')
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {item["titulo"]: item for item in result.anuncios}
        self.assertEqual(by_title["Aprobación del presupuesto municipal"]["categoria"], "Hacienda")
        self.assertEqual(by_title["Aprobación del presupuesto municipal"]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(by_title["Bases de la convocatoria de empleo"]["categoria"], "Empleo")
        self.assertEqual(by_title["Bases de la convocatoria de empleo"]["fecha_publicacion"], "2026-12-04")


if __name__ == "__main__":
    unittest.main()
