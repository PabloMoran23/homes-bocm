import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board

BOARD = "https://campotejar.sedelectronica.es/board/"


def row(doc_id, title, description, date):
    return f'''<tr><td class="class_name"><a href="https://campotejar.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">9/2026</td><td class="class_folderName">Procedimiento Genérico</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">{description}</td>
<td class="class_dateFrom">{date}</td></tr>'''


class CampotejarBoardTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_source_metadata(self):
        html = row("8be32499-975e-499b-91bf-7e0d911b18fc", "CIFRAS ELECTORES", "CIFRAS ELECTORES NOVIEMBRE 2026", "04/12/2026")
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["procedimiento"], "Procedimiento Genérico")
        self.assertIn("preview-document", records[0]["url"])

    def test_reads_more_than_one_page(self):
        first = "<a class=\"more_results\" onclick=\"wicketAjaxGet('/next',null)\">Mostrar más</a>" + row("8be32499-975e-499b-91bf-7e0d911b18fc", "Aviso", "Aviso general", "04/12/2026")
        second = row("7412ffb0-88e1-41fb-bb47-43495be1a649", "Edicto", "Otro aviso", "06/11/2026")
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
