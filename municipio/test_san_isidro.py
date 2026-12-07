import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.adapters.san_isidro import parse_archive_page


BOARD = "https://sanisidro.sedelectronica.es/board/"


def row(doc_id, title):
    return (f'<tr><td class="class_name">{title}</td>'
            f'<td class="class_description">Descripción</td>'
            f'<td><a href="/preview-document/{doc_id}">Ver</a></td></tr>')


class SanIsidroBoardTests(unittest.TestCase):
    def test_reads_notices_of_any_subject_and_follows_pagination(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = ('<table><tr><td class="class_name">Convocatoria de empleo público</td>'
                 '<td class="class_description">Descripción</td>'
                 f'<td><a href="/preview-document/{first_id}">Ver</a></td></tr></table>'
                 '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>')
        second = ('<table><tr><td class="class_name">Aprobación de ordenanza</td>'
                  '<td class="class_description">Descripción</td>'
                  f'<td><a href="/preview-document/{second_id}">Ver</a></td></tr></table>')
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios],
                         ["Convocatoria de empleo público", "Aprobación de ordenanza"])
        self.assertEqual(len({x["id"] for x in result.anuncios}), 2)

    def test_archive_parser_keeps_non_employment_notice_and_next_page(self):
        html = '''<article><h4 class="entry-title"><a href="/edictos/ordenanza/">Aprobación de ordenanza</a></h4>
        <span class="mg-blog-date">4 de mayo de 2025</span><div class="mg-content">Edicto público</div></article>
        <a href="https://sanisidro.es/category/tablon-de-anuncios/page/2/">2</a>'''
        rows, pages = parse_archive_page("https://sanisidro.es/category/tablon-de-anuncios/", html)
        self.assertEqual(rows[0]["titulo"], "Aprobación de ordenanza")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-05-04")
        self.assertEqual(pages, ["https://sanisidro.es/category/tablon-de-anuncios/page/2/"])


if __name__ == "__main__":
    unittest.main()
