import unittest
from urllib.request import Request

from municipio.adapters.tortola_de_henares import PLANNING_URL, parse_planning_page
from municipio.gestiona_board import read_board


class TortolaPlanningParserTests(unittest.TestCase):
    def test_extracts_official_pom_without_inventing_date_or_geometry(self):
        page = '''<a href="/wp-content/uploads/Plan-de-Ordenacion-Municipal-de-Tortola-de-Henares.pdf">Plan de Ordenacion Municipal de Tortola de Henares</a>'''
        rows = parse_planning_page(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["url"], PLANNING_URL)
        self.assertEqual(rows[0]["url_documento"], "https://tortoladehenares.es/wp-content/uploads/Plan-de-Ordenacion-Municipal-de-Tortola-de-Henares.pdf")
        self.assertIsNone(rows[0]["fecha"])
        self.assertIsNone(rows[0]["geometry"])

    def test_rejects_unrelated_or_official_domain_changed(self):
        with self.assertRaises(ValueError):
            parse_planning_page('<a href="https://example.org/Plan-de-Ordenacion-Municipal-de-Tortola-de-Henares.pdf">POM</a>')


class GestionaPaginationTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        first_row = '''<tr><td class="class_name">Acta del Tribunal calificador</td><td class="class_folderCode">EXP-1</td><td class="class_boardCategory">Anuncios</td><td class="class_dateFrom">02/12/2026</td><a href="/preview-document/11111111-1111-4111-8111-111111111111">Ver</a></tr>'''
        second_row = '''<tr><td class="class_name">Corte temporal de suministro de agua</td><td class="class_folderCode">EXP-2</td><td class="class_boardCategory">Anuncios</td><a href="/preview-document/22222222-2222-4222-8222-222222222222">Ver</a></tr>'''
        first = '<table>' + first_row + '</table><a class="more_results" href="#" onclick="wicketAjaxGet(\'/more?page=2\')">Más</a>'
        second_xml = '<ajax-response><component id="results"><![CDATA[' + second_row + ']]></component></ajax-response>'
        responses = [first, second_xml]

        def fake_fetch(request: Request) -> str:
            self.assertIsInstance(request, Request)
            if not responses:
                self.fail("reader requested an unexpected extra page")
            return responses.pop(0)

        result = read_board("https://tortoladehenares.sedelectronica.es/board/", fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(result.anuncios[1]["titulo"], "Corte temporal de suministro de agua")


if __name__ == "__main__":
    unittest.main()
