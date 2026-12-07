import unittest

from municipio.adapters.petra import parse_inventory
from municipio.gestiona_board import read_board


class PetraParserTests(unittest.TestCase):
    def test_planning_inventory_records_keep_official_links(self):
        html = '''<html><div class="prose"><p><a href="/ca/arxius-i-documents/modificacio-nnss-1">Modificació NNSS 1/2025</a></p>
        <p><a href="https://ajpetra.net/sites/cilma_petra/files/acta.pdf">Aprovació inicial acord</a></p></div></html>'''
        rows = parse_inventory(html)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row["url"].startswith("https://") for row in rows))
        self.assertEqual(rows[0]["codigo_ine"], "07041")
        self.assertEqual(rows[0]["tipo"], "planeamiento_urbanistico")

    def test_notice_capture_includes_non_urbanism_and_paginates(self):
        first = '''<table><tr><td class="class_name">Procés selectiu policia local</td>
        <td class="class_folderCode">12/2026</td><td class="class_folderName">Selecció</td>
        <td class="class_boardCategory">Anuncis</td><td class="class_description">Bases de selecció</td>
        <td class="class_dateFrom">02/12/2026</td></tr></table>
        <a class="more_results" onclick="wicketAjaxGet('../?page=2')">Mostrar más</a>'''
        second = '''<table><tr><td class="class_name">Aprovació inicial de modificació NNSS</td>
        <td class="class_folderCode">13/2026</td><td class="class_folderName">Actuacions Urbanístiques</td>
        <td class="class_boardCategory">Anuncis</td><td class="class_description">Exposició pública</td>
        <td class="class_dateFrom">03/12/2026</td></tr></table>'''
        calls = []

        def fetch(request):
            calls.append(request)
            return first if len(calls) == 1 else second

        result = read_board("https://ajpetra.sedelectronica.es/board/", fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["titulo"], "Procés selectiu policia local")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(result.anuncios[1]["titulo"], "Aprovació inicial de modificació NNSS")


if __name__ == "__main__":
    unittest.main()
