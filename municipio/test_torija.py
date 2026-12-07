import unittest

from municipio.gestiona_board import read_board


BOARD = "https://torija.sedelectronica.es/board/"


def row(doc_id, title, category=""):
    return (
        '<tr><td class="class_name"><a href="https://torija.sedelectronica.es/preview-document/'
        + doc_id
        + '" title="'
        + title
        + '">'
        + title
        + '</a></td><td class="class_boardCategory">'
        + category
        + "</td></tr>"
    )


class TorijaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        html = row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo")
        result = read_board(BOARD, fetch=lambda request: html, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo")
        self.assertFalse(result.truncated)

    def test_reads_more_results_page(self):
        first = (
            row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo")
            + '<div id="pager" class="more_results"><a onclick="wicketAjaxGet(\'next\')">Más</a></div>'
        )
        second = (
            '<ajax-response><component id="results"><![CDATA['
            + row("22222222-2222-4222-8222-222222222222", "Ordenanza fiscal")
            + ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]>'
            + "</component></ajax-response>"
        )
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {"Convocatoria de empleo", "Ordenanza fiscal"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
