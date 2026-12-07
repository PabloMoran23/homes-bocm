"""Deterministic parser and pagination checks for Roa's public sources."""
import unittest
import urllib.request

from municipio.adapters.roa import parse_planning_page
from municipio.gestiona_board import read_board


BOARD = "https://roadeduero.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_dateFrom">' + date + "</td>"
        '<td><a href="/preview-document/' + doc_id + '">documento</a></td></tr>'
    )


class RoaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        page = (
            "<html><table>"
            + _row(
                "d342fe59-348e-4ea7-ac6c-14b941a8f5a7",
                "Anuncio de la convocatoria",
                "Órganos de gobierno",
                "03/12/2026",
            )
            + "</table></html>"
        )

        class FakeRequest:
            def __init__(self, value):
                self.value = value

        def fetch(request):
            self.assertIsInstance(request, urllib.request.Request)
            return page

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Órganos de gobierno")
        self.assertTrue(result.anuncios[0]["url"].startswith("https://roadeduero.sedelectronica.es/preview-document/"))
        self.assertFalse(result.truncated)

    def test_shared_reader_follows_show_more_to_second_page(self):
        first = (
            "<html><table>"
            + _row("11111111-1111-4111-8111-111111111111", "Bando de prueba", "Bandos", "01/12/2026")
            + '</table><a class="more_results" href="/next" onclick="wicketAjaxGet(\'/next\')">Más</a></html>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + "<table>"
            + _row("22222222-2222-4222-8222-222222222222", "Convocatoria de pleno", "Órganos de gobierno", "02/12/2026")
            + "</table>"
            + "]]></component></ajax-response>"
        )
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "Convocatoria de pleno")
        self.assertFalse(result.truncated)


class RoaPlanningTests(unittest.TestCase):
    def test_planning_row_preserves_published_dates_and_document_link(self):
        page = """<table class="cuadroAplicacion">
        <tr><th>Libro</th><th>Instrumento</th><th>Fecha de publicación</th><th>Fecha de acuerdo</th><th>Título</th></tr>
        <tr><td>PU</td><td>NUM</td><td>30/09/2005</td><td>14/06/2005</td><td>Normas Urbanísticas Municipales</td>
        <td><a href="/PlanPublica/ldoc_files.do?cDocId=283073">Documentos</a></td></tr></table>"""
        row = parse_planning_page(page, "https://servicios.jcyl.es/PlanPublica/search.do")[0]
        self.assertEqual(row["fecha_publicacion"], "2005-09-30")
        self.assertEqual(row["fecha_acuerdo"], "2005-06-14")
        self.assertEqual(row["url"], "https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId=283073")


if __name__ == "__main__":
    unittest.main()
