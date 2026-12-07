import unittest
from unittest.mock import patch

from municipio.adapters.cistierna import CistiernaAyuntamientoAdapter, parse_edictos_page, parse_plau_page
from municipio.gestiona_board import BoardResult


class CistiernaParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_category_date_and_attachment(self):
        page = '''<table><tr class="__dt_row">
          <td><a class="package-title" href="https://www.cistierna.es/download/convocatoria-pleno/">Convocatoria del Pleno</a></td>
          <td><a class="sbyc">Tablón de Edictos</a></td>
          <td class="__dt_update_date">28 octubre, 2019</td>
          <td><a data-downloadurl="https://www.cistierna.es/download/convocatoria-pleno/?file=1">Descargar PDF</a></td>
        </tr></table>'''
        rows, next_url = parse_edictos_page(page, "https://www.cistierna.es/documentos/?tax=x")
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria del Pleno")
        self.assertEqual(rows[0]["fecha_publicacion"], "2019-10-28")
        self.assertEqual(rows[0]["categoria"], "Tablón de Edictos")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.cistierna.es/download/convocatoria-pleno/?file=1")

    def test_archive_pagination_is_followed_and_union_is_deduplicated(self):
        first = '''<table><tr class="__dt_row"><td><a class="package-title" href="https://www.cistierna.es/download/a/">Bando de matrícula</a></td>
          <td><a class="sbyc">Tablón de Edictos</a></td><td class="__dt_update_date">7 agosto, 2019</td></tr></table>
          <a class="next page-numbers" href="https://www.cistierna.es/documentos/page/2/?tax=x">Siguiente</a>'''
        second = '''<table><tr class="__dt_row"><td><a class="package-title" href="https://www.cistierna.es/download/b/">Edicto de cobranza</a></td>
          <td><a class="sbyc">Tablón de Edictos</a></td><td class="__dt_update_date">30 septiembre, 2019</td></tr></table>'''

        class Response:
            def __init__(self, text, url):
                self.text, self.url = text, url
            def raise_for_status(self):
                pass

        board_result = BoardResult("https://cistierna.sedelectronica.es/board/", [
            {"id": "gestiona-1", "titulo": "Bando de matrícula", "fecha_publicacion": "2019-08-07"}
        ], 1, False)
        with patch("municipio.adapters.cistierna.read_board", return_value=board_result), patch(
            "municipio.adapters.cistierna.requests.get",
            side_effect=[Response(first, "https://www.cistierna.es/documentos/?tax=x"),
                         Response(second, "https://www.cistierna.es/documentos/page/2/?tax=x")],
        ) as get:
            result = CistiernaAyuntamientoAdapter("cistierna").read_anuncios(board_result.board_url)
        self.assertEqual(get.call_count, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 3)
        self.assertEqual(result.anuncios[0]["id"], "gestiona-1")

    def test_plau_retains_published_and_agreement_dates(self):
        page = '''<table><tr><th>Libro</th><th>Instrumento</th><th>Fecha de publicación</th><th>Fecha de acuerdo</th><th>Título</th></tr>
          <tr><td>PU</td><td>NS</td><td>30/11/2026</td><td>05/06/2001</td><td>Modificación de las Normas Subsidiarias</td>
          <td><a href="/PlanPublica/openDocuIndice.do?cDocId=302094">Documento</a></td></tr></table>'''
        rows = parse_plau_page(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-30")
        self.assertEqual(rows[0]["fecha_acuerdo"], "2001-06-05")
        self.assertEqual(rows[0]["documentos"][0]["url"].split("?")[1], "cDocId=302094")


if __name__ == "__main__":
    unittest.main()
