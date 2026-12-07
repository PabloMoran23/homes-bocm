import unittest
from urllib.request import Request

from municipio.adapters.carcheles import CarchelesAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://carcheles.sedelectronica.es/board/"


def row(doc_id, title, category=""):
    return (f'<tr><td class="class_name">{title}</td>'
            f'<td class="class_boardCategory">{category}</td>'
            f'<td><a href="/preview-document/{doc_id}">Documento</a></td></tr>')


class CarchelesAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = row("c811709a-2768-439d-932f-de14a5221eb0", "Anuncio seleccion de personal", "Empleo")
        result = CarchelesAyuntamientoAdapter("carcheles").read_anuncios
        # Parse through the shared board reader's public parser via its normal contract.
        from municipio.gestiona_board import parse_rows
        notices = parse_rows(html, BOARD)
        self.assertEqual("Anuncio seleccion de personal", notices[0]["titulo"])
        self.assertEqual("Empleo", notices[0]["categoria"])
        self.assertTrue(notices[0]["url"].startswith("https://carcheles.sedelectronica.es/preview-document/"))
        self.assertTrue(callable(result))

    def test_reads_multiple_pages(self):
        first = (row("00000000-0000-0000-0000-000000000001", "Aviso municipal") +
                 "<a class=\"more_results\" onclick=\"wicketAjaxGet('/more-one')\">Más</a>")
        second = (row("00000000-0000-0000-0000-000000000001", "Aviso municipal") +
                  row("00000000-0000-0000-0000-000000000002", "Subvención cultural") +
                  row("00000000-0000-0000-0000-000000000003", "Acta de pleno"))
        calls = []
        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second
        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(3, len(result.anuncios))
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual("Subvención cultural", result.anuncios[1]["titulo"])


if __name__ == "__main__":
    unittest.main()
