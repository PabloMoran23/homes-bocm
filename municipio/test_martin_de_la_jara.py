import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


def row(doc_id, title, category="Anuncios"):
    return f'''<tr><td class="class_name"><a href="https://martindelajara.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
<td class="class_dateFrom">04/12/2026</td></tr>'''


BOARD = "https://martindelajara.sedelectronica.es/board/"


class MartinDeLaJaraBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata(self):
        html = row("9587d52a-31fa-4b3a-9fac-60b9562e0326", "Convocatoria de empleo", "Empleo")
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Empleo")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(records[0]["expediente"], "EXP-1")

    def test_reader_visits_next_page(self):
        first = row("9587d52a-31fa-4b3a-9fac-60b9562e0326", "Aviso uno")
        first += """<a class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a>"""
        second = row("9587d52a-31fa-4b3a-9fac-60b9562e0327", "Aviso dos")
        visited = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(visited), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
