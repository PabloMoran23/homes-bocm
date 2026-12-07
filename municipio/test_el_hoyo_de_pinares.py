import unittest
from urllib.request import Request

from municipio.adapters.el_hoyo_de_pinares import parse_planning_inventory
from municipio.gestiona_board import parse_rows, read_board


def _notice(doc_id: str, title: str, category: str = "") -> str:
    category_cell = f'<td class="class_boardCategory">{category}</td>' if category else ""
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-2026/4</td>'
        '<td class="class_folderName">General</td>'
        f"{category_cell}"
        '<td class="class_description">Public notice</td>'
        '<td class="class_dateFrom">06/12/2026</td></tr>'
    )


class ElHoyoDePinaresParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = "<table>" + _notice(
            "11111111-1111-4111-8111-111111111111", "Convocatoria de empleo público", "Empleo"
        ) + "</table>"
        rows = parse_rows(html, "https://elhoyodepinares.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(rows[0]["expediente"], "EXP-2026/4")

    def test_shared_reader_follows_all_pages(self):
        board = "https://elhoyodepinares.sedelectronica.es/board/"
        first = (
            '<table>' + _notice("11111111-1111-4111-8111-111111111111", "Aviso municipal") +
            '</table><a class="more_results" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        second = '<table>' + _notice(
            "22222222-2222-4222-8222-222222222222", "Aprobación de presupuesto"
        ) + "</table>"
        visited = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if request.full_url == board else second

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, [board, "https://elhoyodepinares.sedelectronica.es/next"])

    def test_planning_inventory_preserves_document_dates(self):
        page = """<table><tr><th>Libro</th><th>Instrumento</th><th>Fecha de publicación</th>
        <th>Fecha de acuerdo</th><th>Título</th></tr><tr><td>PU</td><td>NS</td>
        <td>14/05/1998</td><td>26/02/1998</td><td>NORMAS SUBSIDIARIAS</td>
        <td><a href="/PlanPublica/openDocuIndice.do?cDocId=276921"></a></td></tr></table>"""
        rows = parse_planning_inventory(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "1998-05-14")
        self.assertEqual(rows[0]["fecha_acuerdo"], "1998-02-26")
        self.assertEqual(rows[0]["url"], "https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=276921")


if __name__ == "__main__":
    unittest.main()
