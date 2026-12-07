"""Deterministic tests for the San Justo de la Vega board configuration."""
from __future__ import annotations

import unittest

from municipio.adapters.san_justo_de_la_vega import parse_planning_inventory, read_municipal_archive
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://sanjustodelavega.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento genérico</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Publicado para consulta</td>'
        '<td class="class_dateFrom">06/12/2026</td></tr>'
    )


def _more(page: int) -> str:
    return (
        '<a id="pager" class="more_results" '
        f'onclick="wicketAjaxGet(\'/board?pagina={page}\')">Mostrar más</a>'
    )


class GestionaBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_source_metadata(self):
        page = _row(
            "11111111-1111-4111-8111-111111111111",
            "Fiesta infantil de Navidad",
            "Cultura",
        )
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Fiesta infantil de Navidad")
        self.assertEqual(rows[0]["categoria"], "Cultura")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(
            rows[0]["url"],
            "https://sanjustodelavega.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111",
        )

    def test_reads_all_pages_and_deduplicates(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        responses = [
            _row(first_id, "Fiesta infantil de Navidad", "Cultura") + _more(2),
            _row(second_id, "Aprobación de las normas urbanísticas", "Urbanismo") + _more(3),
            '<ajax-response><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            "]]></component></ajax-response>",
        ]
        requested = []

        def fetch(request):
            requested.append(request.full_url)
            return responses.pop(0)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(set(row["id"] for row in result.anuncios)), 2)
        self.assertEqual(len(requested), 3)
        self.assertEqual(result.anuncios[0]["categoria"], "Cultura")

    def test_reads_all_pages_of_the_municipal_archive(self):
        listing = "https://www.aytosanjustodelavega.es/ayuntamiento/tablon-de-anuncios/"
        first = listing + "?page=1"
        second = listing + "?page=2"
        article_one = "https://www.aytosanjustodelavega.es/_contenidos/tablon-de-anuncios/2026/aviso.html"
        article_two = "https://www.aytosanjustodelavega.es/_contenidos/tablon-de-anuncios/2025/bando.html"

        class Response:
            def __init__(self, text, url):
                self.text = text
                self.url = url

            def raise_for_status(self):
                return None

        pages = {
            listing: f'<h3><a href="{article_one}">Aviso cultural</a></h3><div>Fecha de publicación</div><div>2026</div><div class="pagination"><a href="{second}">Siguiente</a></div>',
            second: f'<h3><a href="{article_two}">Bando</a></h3><div>Fecha de publicación</div><div>2025</div>',
            article_one: '<p>Fri Dec 04 00:00:00 CET 2026</p>',
            article_two: '<p>Mon May 12 00:00:00 CEST 2025</p>',
        }
        visited = []

        def fake_get(url, **kwargs):
            visited.append(url)
            return Response(pages[url], url)

        result = read_municipal_archive(BOARD, get=fake_get)

        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Aviso cultural", "Bando"])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2025-05-12")
        self.assertEqual(visited[:2], [listing, second])

    def test_parses_verified_planning_feed_with_explicit_dates(self):
        html = """
        <h1>SAN JUSTO DE LA VEGA</h1><p>Código INE: 24148</p>
        <table><tr><th>Libro</th><th>Instrumento</th><th>Fecha de publicación</th>
        <th>Fecha de acuerdo</th><th>Título</th></tr>
        <tr><td>PU</td><td>NUM</td><td>27/10/2003</td><td>03/03/2003</td>
        <td>NORMAS URBANÍSTICAS MUNICIPALES</td><td><a href="/PlanPublica/ldoc_files.do?cDocId=281363">PDF</a></td></tr>
        </table>
        """
        rows = parse_planning_inventory(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2003-10-27")
        self.assertEqual(rows[0]["fecha_acuerdo"], "2003-03-03")
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId=281363")


if __name__ == "__main__":
    unittest.main()
