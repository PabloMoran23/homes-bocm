import unittest

from municipio.adapters.riosa import PLANNING_URL, parse_planning_inventory
from municipio.gestiona_board import parse_rows, read_board


class RiosaAdapterTests(unittest.TestCase):
    def test_planning_inventory_has_stable_document_link_and_no_inferred_date(self):
        page = f'''<html><body><a href="/documents/513878/2763972/plangralordenacion.pdf/e8dc80fc-00d3-4d29-9894-1177fa4df0b4">Plan General de Ordenación y Catalogo urbanístico Ayuntamiento de Riosa</a></body></html>'''
        rows = parse_planning_inventory(page, PLANNING_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "33058")
        self.assertEqual(rows[0]["url_documento"], "https://www.ayuntamientoriosa.com/documents/513878/2763972/plangralordenacion.pdf/e8dc80fc-00d3-4d29-9894-1177fa4df0b4")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertTrue(rows[0]["id"].startswith("riosa-plan-"))

    def test_non_urbanism_notice_is_preserved(self):
        html = '''<table><tr><td class="class_name">BANDO venta ambulante 2026</td><td class="class_folderCode">1172/2026</td><td class="class_folderName">Autorizaciones de Venta Ambulante</td><td class="class_boardCategory">Bandos</td><td class="class_description">Periodo de cobranza de tasa por industrias callejeras y ambulantes</td><td class="class_dateFrom">01/12/2026</td><td><a href="https://riosa.sedelectronica.es/preview-document/2110e58e-6d0e-4bdb-85bf-526e4db262e4">documento</a></td></tr></table>'''
        rows = parse_rows(html, "https://riosa.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO venta ambulante 2026")
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")

    def test_shared_reader_follows_multiple_notice_pages(self):
        board = "https://riosa.sedelectronica.es/board/"
        first = '''<table><tr><td class="class_name">BANDO venta ambulante 2026</td><td class="class_folderCode">1172/2026</td><td class="class_boardCategory">Bandos</td><td class="class_dateFrom">01/12/2026</td><td><a href="https://riosa.sedelectronica.es/preview-document/2110e58e-6d0e-4bdb-85bf-526e4db262e4">doc</a></td></tr></table><a class="more_results" id="more" href="#" onclick="wicketAjaxGet('../?page=2')">Mostrar más</a>'''
        second = '''<table><tr><td class="class_name">Anuncio convocatoria empleo</td><td class="class_folderCode">621/2026</td><td class="class_boardCategory">Empleo Público</td><td class="class_dateFrom">03/12/2026</td><td><a href="https://riosa.sedelectronica.es/preview-document/bf39d840-eb30-4d57-9c22-405d8e11606d">doc</a></td></tr></table>'''
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(board, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Empleo Público")


if __name__ == "__main__":
    unittest.main()
