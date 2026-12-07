import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://lafontdelafiguera.sedelectronica.es/board/"


def row(doc, title, category):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EX-1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">01/02/2026</td>'
        '<td><a href="/preview-document/' + doc + '">document</a></td></tr>'
    )


class LaFontDeLaFigueraBoardTests(unittest.TestCase):
    def test_reads_multiple_pages_and_keeps_non_urbanism_notice(self):
        first = (
            '<div id="pager"><a class="more_results" '
            'onclick="wicketAjaxGet(\'/board?more=1\')">Mostrar más</a></div>'
            + row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Ocupación pública")
        )
        last = (
            '<ajax-response><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component><component id="rows"><![CDATA['
            + row("22222222-2222-4222-8222-222222222222", "Aprobación de ordenanza", "Normativa")
            + ']]></component></ajax-response>'
        )
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else last

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Ocupación pública")
        self.assertEqual(result.anuncios[1]["categoria"], "Normativa")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-02-01")
        self.assertEqual(len({record["id"] for record in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
