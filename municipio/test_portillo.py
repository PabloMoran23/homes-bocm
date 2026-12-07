import unittest

from municipio.gestiona_board import read_board


def _notice(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Procedimiento general</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción</td>
    <td class="class_dateFrom">01/12/2026</td>
    <td><a href="/preview-document/{doc_id}"></a></td></tr>'''


class PortilloAnnouncementTests(unittest.TestCase):
    def test_captures_non_urbanism_notice_and_follows_more_page(self):
        board = "https://portillo.sedelectronica.es/board/"
        first = '''<table><tbody>''' + _notice(
            "11111111-1111-4111-8111-111111111111",
            "Oferta de empleo público",
            "Empleo público",
        ) + '''</tbody></table><a class="more_results" href="/board?more=1" onclick="wicketAjaxGet('/board?more=1')">Mostrar más</a>'''
        second = '''<ajax-response>''' + _notice(
            "22222222-2222-4222-8222-222222222222",
            "Aprobación de ordenanza",
            "Anuncios",
        ) + "</ajax-response>"
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(board, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(result.anuncios[1]["categoria"], "Anuncios")


if __name__ == "__main__":
    unittest.main()
