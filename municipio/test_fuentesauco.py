import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.adapters.fuentesauco import parse_municipal_archive, parse_planning_inventory


BOARD = "https://fuentesauco.sedelectronica.es/board/"


def row(doc_id, title):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_description">Detalle</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class FuentesaucoBoardTests(unittest.TestCase):
    def test_planning_inventory_parser_uses_explicit_official_link(self):
        document = '<a href="/web/detail.html?seccion=s_fdoc_d4_v1.jsp&contenido=2983">Aprobación inicial del plan</a>'
        records = parse_planning_inventory(document, "https://www.fuentesauco.es/web/list.html")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fecha_publicacion"], None)

    def test_municipal_archive_preserves_non_planning_items_and_date(self):
        url = "https://www.fuentesauco.es/web/list.html?codbusqueda=1617"
        html = '<table><tr><td>ANUNCIO CONTRATACIÓN</td><td>20 de octubre de 2017</td><td><a href="/web/doc.html?contenido=3035">PDF</a></td></tr></table>'
        records = parse_municipal_archive(html, url)
        self.assertEqual(records[0]["fecha_publicacion"], "2017-10-20")
        self.assertEqual(records[0]["categoria"], "Convocatorias")

    def test_reads_non_urbanism_notice_without_filtering(self):
        page = '<table>' + row("00000000-0000-0000-0000-000000000001", "BANDO CONTENEDORES") + '</table>'
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "BANDO CONTENEDORES")
        self.assertFalse(result.truncated)

    def test_reads_second_page_and_deduplicates(self):
        first = (
            '<table>' + row("00000000-0000-0000-0000-000000000001", "BANDO") + '</table>'
            """<a class="more_results" href="#" onclick="wicketAjaxGet('/next', null, null)">Más</a>"""
        )
        second = '<ajax-response>' + row("00000000-0000-0000-0000-000000000002", "EMPLEO") + '</ajax-response>'
        calls = []

        def fetch(request: Request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "EMPLEO")


if __name__ == "__main__":
    unittest.main()
