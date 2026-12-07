import unittest
from urllib.request import Request

from municipio.adapters.valderas import ValderasAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://aytovalderas.sedelectronica.es/board/"


def row(doc_id, title, category):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class ValderasBoardTests(unittest.TestCase):
    def test_archive_parser_follows_archive_page_link(self):
        html = (
            '<a href="/_contenidos/tablon-de-anuncios/aviso.html">Aviso de corte de agua</a>'
            '<a href="?page=2">Siguiente »</a>'
        )
        rows, next_page = ValderasAyuntamientoAdapter.parse_archive_page(
            html, "https://www.aytovalderas.es/ayuntamiento/tablon-de-anuncios/indexOld.html"
        )
        self.assertEqual(rows[0]["titulo"], "Aviso de corte de agua")
        self.assertEqual(next_page, "https://www.aytovalderas.es/ayuntamiento/tablon-de-anuncios/indexOld.html?page=2")

    def test_non_urbanism_notice_is_preserved(self):
        first = '<table>' + row(
            "11111111-1111-4111-8111-111111111111", "Convocatoria de Pleno", "Órganos de gobierno"
        ) + '</table>'

        result = read_board(BOARD, fetch=lambda request: first, delay_s=0)

        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Órganos de gobierno")
        self.assertEqual(result.anuncios[0]["titulo"], "Convocatoria de Pleno")
        self.assertFalse(result.truncated)

    def test_reader_follows_additional_page(self):
        first = (
            '<table>' + row("11111111-1111-4111-8111-111111111111", "Aviso uno", "Anuncios") + '</table>'
            '<a id="pager" class="more_results" href="/more-one">wicketAjaxGet(\'/more-one\')</a>'
        )
        second = (
            '<ajax-response>' + row("22222222-2222-4222-8222-222222222222", "Aviso dos", "Empleo")
            + '<a id="pager" class="more_results" href="/more-two">wicketAjaxGet(\'/more-two\')</a>'
            + '</ajax-response>'
        )
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, max_clicks=1, delay_s=0, sleep=lambda _: None)

        self.assertEqual(result.clicks, 1)
        self.assertEqual([a["titulo"] for a in result.anuncios], ["Aviso uno", "Aviso dos"])
        self.assertTrue(result.truncated)  # cap reached while another page remained
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
