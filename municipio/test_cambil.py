import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://cambil.sedelectronica.es/board/"


def row(doc_id, title, description, date):
    return f'''<tr><td class="class_name"><a href="{BOARD.rstrip('/')}/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">{description}</td>
<td class="class_dateFrom">{date}</td></tr>'''


class CambilBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        page = '<table>' + row("00000000-0000-0000-0000-000000000001", "Padrón fiscal", "Agua", "03/12/2026") + '</table>'
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Padrón fiscal")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")

    def test_reads_second_wicket_page(self):
        first = '<table>' + row("00000000-0000-0000-0000-000000000001", "Aviso", "Texto", "03/12/2026") + '</table>'
        first += "<a class=\"more_results\" onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>"
        second = '<ajax-response>' + row("00000000-0000-0000-0000-000000000002", "Deporte", "Actividad", "02/12/2026") + '</ajax-response>'
        pages = [first, second]
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return pages.pop(0)

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(requested[1].endswith("/next"))


if __name__ == "__main__":
    unittest.main()
