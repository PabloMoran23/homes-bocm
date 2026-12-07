import unittest
from urllib.parse import urlparse

from municipio.adapters.fuenlabrada_de_los_montes import parse_sitex
from municipio.gestiona_board import read_board


BOARD = "https://fuenlabradadelosmontes.sedelectronica.es/board/"


def row(doc_id, title, category):
    return (f'<tr><td class="class_name">{title}</td>'
            '<td class="class_folderCode">EXP-1</td>'
            '<td class="class_folderName">Avisos</td>'
            f'<td class="class_boardCategory">{category}</td>'
            '<td class="class_description">Descripción</td>'
            '<td class="class_dateFrom">06/12/2026</td>'
            f'<td><a href="/preview-document/{doc_id}">PDF</a></td></tr>')


class FuenlabradaAdapterTests(unittest.TestCase):
    def test_sitex_parser_preserves_official_identity_and_metadata(self):
        page = """<html><h1>Plan General Municipal</h1><p>Fuenlabrada de los Montes</p>
        <table><tr><th>Estado</th><td>Vigente</td></tr>
        <tr><th>Referencia</th><td>PGM</td></tr></table></html>"""
        record = parse_sitex(page, "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37059")
        self.assertEqual(record["codigo_ine"], "06051")
        self.assertEqual(record["estado"], "Vigente")
        self.assertEqual(record["expediente"], "PGM")
        self.assertFalse(any(key.startswith("fecha") for key in record))

    def test_shared_board_reader_captures_non_urban_notice_across_pages(self):
        first = ("<table id='AdvertisementBoardListPanel'><tbody>" +
                 row("11111111-1111-4111-8111-111111111111", "Aviso de corte de agua", "Anuncios") +
                 "</tbody></table><a class=\"more_results\" href=\"/board/?wicket:interface=next\" "
                 "onclick=\"wicketAjaxGet('/board/?wicket:interface=next')\">Más</a>")
        second = ("<table id='AdvertisementBoardListPanel'><tbody>" +
                  row("22222222-2222-4222-8222-222222222222", "Bando de fiestas", "Bandos") +
                  "</tbody></table>")
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("Aviso de corte de agua", {a["titulo"] for a in result.anuncios})
        self.assertTrue(all(urlparse(a["url"]).scheme == "https" for a in result.anuncios))


if __name__ == "__main__":
    unittest.main()
