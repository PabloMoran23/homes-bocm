import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://esteribar.sedelectronica.es/board/"
FIRST = '''<table><tr><td class="class_name">Anuncio general</td><td class="class_folderCode">A-1</td></tr>
<a class="more_results" id="pager" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a></table>'''
SECOND = '''<table><tr><td class="class_name">Aviso municipal</td><td class="class_folderCode">A-2</td></tr></table>'''


class GestionaPaginationTests(unittest.TestCase):
    def test_reads_non_urban_notice_and_next_page(self):
        responses = iter([FIRST, SECOND])
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Anuncio general", "Aviso municipal"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requests, [BOARD, "https://esteribar.sedelectronica.es/next"])


if __name__ == "__main__":
    unittest.main()
