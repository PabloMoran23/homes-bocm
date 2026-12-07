import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://balanegra.sedelectronica.es/board/"


def row(doc_id, title, category):
    return f'''<tr><td class="class_name"><a href="https://balanegra.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">{doc_id}</td><td class="class_folderName">Procedimiento</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">01/02/2026</td></tr>'''


class BalanegraBoardTests(unittest.TestCase):
    def test_reads_all_categories_and_paginates(self):
        first = '<table>' + row("00000000-0000-0000-0000-000000000001", "Convocatoria", "Empleo Público")
        first += '</table><a class="more_results" id="pager">wicketAjaxGet("/next")</a>'
        second = '<table>' + row("00000000-0000-0000-0000-000000000002", "Aprobación ordenanza", "Normativa") + '</table>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["categoria"] for x in result.anuncios], ["Empleo Público", "Normativa"])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-02-01")
        self.assertEqual(result.anuncios[1]["url"], "https://balanegra.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000002")

    def test_deduplicates_repeated_page_rows(self):
        doc = "00000000-0000-0000-0000-000000000003"
        page = '<table>' + row(doc, "Aviso", "Otros") + '</table>'
        result = read_board(BOARD, fetch=lambda _: page, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
