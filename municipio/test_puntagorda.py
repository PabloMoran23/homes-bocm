import unittest
from unittest.mock import patch

from municipio.adapters.puntagorda import parse_category_page, parse_official_archive, parse_planning_inventory
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">' + title + '</td>'
        '<td class="class_dateFrom">03/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class PuntagordaAdapterTests(unittest.TestCase):
    def test_archive_includes_non_urbanism_and_original_category(self):
        html = '''<table class="tbAnuncios"><tr><td colspan="2">Miércoles, 06 de Mayo de 2016</td></tr>
        <tr><td>Acta de selección de auxiliares de enfermería</td><td><a href="https://files.example/acta.pdf">Leer documento</a></td></tr></table>'''
        notices = parse_official_archive(html)
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["categoria"], "Anuncios Oficiales")
        self.assertEqual(notices[0]["titulo"], "Acta de selección de auxiliares de enfermería")
        self.assertEqual(notices[0]["fecha_publicacion"], "2016-05-06")
        self.assertEqual(notices[0]["url"], "https://files.example/acta.pdf")

    def test_gestiona_reader_follows_next_page_and_keeps_non_urbanism_notice(self):
        board = "https://puntagorda.sedelectronica.es/board/"
        first = (
            '<table>' + _row("11111111-1111-1111-1111-111111111111", "Convocatoria de empleo", "Empleo")
            + """</table><a class="more_results" onclick="wicketAjaxGet('/next')">Más</a>"""
        )
        second = ('<ajax-response><component id="results"><![CDATA[' +
                  '<table>' + _row("22222222-2222-2222-2222-222222222222", "Bando de fiestas", "Anuncios") +
                  '</table>]]></component></ajax-response>')
        pages = [first, second]

        def fake_fetch(_request):
            return pages.pop(0)

        with patch("municipio.gestiona_board._opener"):
            result = read_board(board, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-03")

    def test_planning_inventory_has_stable_id_and_documented_date(self):
        html = '''<table><tr><td>2006/0260</td><td>PGO</td><td>A</td>
        <td>PLAN GENERAL DE ORDENACIÓN DE PUNTAGORDA (ADAPTACIÓN A DIRECTRICES Y PTET)</td>
        <td>01/10/2010</td><td>04/11/2010</td><td></td><td>Disponible</td><td>L</td>
        <td><a href="expedienteUrbanistico.jsp?numexp=2006%2f0260">2006/0260</a></td></tr></table>'''
        rows = parse_planning_inventory(html, "https://example.test/planning")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["expediente"], "2006/0260")
        self.assertEqual(rows[0]["fecha_publicacion"], "2010-11-04")
        self.assertEqual(rows[0]["url"], "https://example.test/expedienteUrbanistico.jsp?numexp=2006%2f0260")

    def test_official_category_parser_exposes_next_page(self):
        html = '''<article><h2 class="entry-title"><a href="https://www.puntagorda.es/bando-agua/">Bando corte de agua</a></h2>
        <time datetime="2024-01-11T13:24:20+00:00"></time><div class="entry-content">Aviso municipal.</div></article>
        <a class="next" href="/category/anuncios-oficiales/page/2/">Siguiente</a>'''
        rows, next_page = parse_category_page(html, "https://www.puntagorda.es/category/anuncios-oficiales/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Anuncios Oficiales")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-01-11")
        self.assertEqual(next_page, "https://www.puntagorda.es/category/anuncios-oficiales/page/2/")

    def test_category_direct_pdf_keeps_notice_date_and_stable_document_link(self):
        html = '''<article><time datetime="2014-06-01T13:22:19+00:00"></time>
        <div class="entry-content"><a href="https://www.puntagorda.es/wp-content/uploads/2016/05/ANUNCIO.pdf">Leer documento</a></div></article>'''
        rows, _ = parse_category_page(html, "https://www.puntagorda.es/category/anuncios-oficiales/page/5/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2014-06-01")
        self.assertEqual(rows[0]["titulo"], "Anuncio")
        self.assertTrue(rows[0]["documento_directo"])


if __name__ == "__main__":
    unittest.main()
