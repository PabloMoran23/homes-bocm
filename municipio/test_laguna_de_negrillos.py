import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.adapters.laguna_de_negrillos import parse_plau


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">doc</a></td></tr>'
    )


class LagunaDeNegrillosTests(unittest.TestCase):
    def test_plau_preserves_documented_dates_and_links(self):
        html = '''<table><tr><th>head</th></tr>
        <tr><td>03/10/2002</td><td>05/11/2001</td><td>NORMAS SUBSIDIARIAS DE PLANEAMIENTO MUNICIPAL</td><td>PU</td><td>NS</td>
        <td><a href="#listado">#listado</a><a href="/PlanPublica/ldoc_files.do?cDocId=281223">files</a></td></tr></table>'''
        rows = parse_plau(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2002-10-03")
        self.assertEqual(rows[0]["fecha_acuerdo"], "2001-11-05")
        self.assertEqual(rows[0]["url_documento"], "https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId=281223")

    def test_employment_notice_is_retained_and_ajax_page_is_followed(self):
        board = "https://lagunadenegrillos.sedelectronica.es/board/"
        first = '<table>' + _row("00000000-0000-0000-0000-000000000001", "Bases auxiliar", "Empleo Público") + '</table>'
        first += '<a class="more_results" href="/next" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        second = '<ajax-response>' + _row("00000000-0000-0000-0000-000000000002", "Bando de fiestas") + '</ajax-response>'
        requests = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(board, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertIn("/next", requests[1])


if __name__ == "__main__":
    unittest.main()
