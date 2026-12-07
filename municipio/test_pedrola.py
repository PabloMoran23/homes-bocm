import unittest
from pathlib import Path

from municipio.adapters.pedrola import PGOU_URL, parse_pgou_page
from municipio.gestiona_board import read_board


class PedrolaAdapterTests(unittest.TestCase):
    def test_pgou_parser_keeps_official_dates_and_documents(self):
        html = '''<h1>PGOU</h1><p>Plan General de Ordenación Urbana de Pedrola.
        El PGOU se aprobó de forma definitiva el 10 de junio de 2022. El 9 de julio
        de 2022 se publicaron las normas.</p>
        <a href="/uploads/pgou.pdf">Normas urbanísticas</a>'''
        row = parse_pgou_page(html, PGOU_URL)[0]
        self.assertEqual(row["codigo_ine"], "50204")
        self.assertEqual(row["fecha_aprob"], "2022-06-10")
        self.assertEqual(row["fecha_publicacion"], "2022-07-09")
        self.assertEqual(row["documentos"][0]["url"], "https://www.pedrola.es/uploads/pgou.pdf")

    def test_non_urbanism_notice_is_not_filtered_and_second_page_is_read(self):
        board = "https://pedrola.sedelectronica.es/board/"

        def row(doc_id, title, description):
            return (f'<tr><td class="class_name">{title}</td>'
                    f'<td class="class_description">{description}</td>'
                    f'<td><a href="/preview-document/{doc_id}">document</a></td></tr>')

        first = ("<table>" + row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Selección")
                 + '</table><a class="more_results" onclick="wicketAjaxGet(\'/page-two\')">Más</a>')
        second = "<table>" + row("00000000-0000-0000-0000-000000000002", "Fiestas locales", "Calendario") + "</table>"
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(board, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("Fiestas locales", [a["titulo"] for a in result.anuncios])
        self.assertEqual(result.anuncios[0]["fuente"], "gestiona")


if __name__ == "__main__":
    unittest.main()
