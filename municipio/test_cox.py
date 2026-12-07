import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://cox.sedelectronica.es/board/"


def row(doc_id, title, category=""):
    return f'''<tr><td class="class_name"><a href="https://cox.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento municipal</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">03/12/2026</td></tr>'''


class CoxBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = row("49931cd9-1f4e-4318-a2df-917e86f85dc0", "Acta de selección", "Empleo Público")
        from municipio.gestiona_board import parse_rows
        notice = parse_rows(page, BOARD)[0]
        self.assertEqual(notice["titulo"], "Acta de selección")
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notice["expediente"], "EXP-1")

    def test_reads_more_than_one_page(self):
        first = '<table>' + row("49931cd9-1f4e-4318-a2df-917e86f85dc0", "Acta de selección") + '</table>'
        first += '''<a class="more_results" onclick="wicketAjaxGet('next-page',null,null);">Mostrar más</a>'''
        second = '<table>' + row("0038469a-a69f-468e-a92f-1fe88f080822", "Bando municipal") + '</table>'
        requested = []

        def fetch(request: Request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["titulo"] for notice in result.anuncios}, {"Acta de selección", "Bando municipal"})


if __name__ == "__main__":
    unittest.main()
