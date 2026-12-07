import unittest

from municipio.adapters.villanueva_de_la_jara import parse_planning_documents
from municipio.gestiona_board import read_board


class VillanuevaDeLaJaraParserTests(unittest.TestCase):
    def test_planning_documents_keep_official_preview_links(self):
        page = '''<html><body>
          <a href="/preview-document/11111111-1111-4111-8111-111111111111">DOC POM</a>
          <a href="/preview-document/22222222-2222-4222-8222-222222222222">Memoria</a>
          <a href="/preview-document/11111111-1111-4111-8111-111111111111">DOC POM</a>
          <a href="https://example.org/preview-document/33333333-3333-4333-8333-333333333333">external</a>
        </body></html>'''
        docs = parse_planning_documents(page)
        self.assertEqual([d["titulo"] for d in docs], ["DOC POM", "Memoria"])
        self.assertEqual(docs[0]["url"], "https://villanuevadelajara.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_non_urbanism_notice_is_kept_across_pages(self):
        board = "https://villanuevadelajara.sedelectronica.es/board/"
        first = '''<table><tr><td class="class_name">CONVOCATORIA EMPLEO</td>
          <td class="class_folderCode">EXP-1</td><td class="class_folderName">Empleo</td>
          <td class="class_boardCategory">Personal</td><td class="class_description">Una plaza</td>
          <td class="class_dateFrom">02/12/2026</td></tr></table>
          <a class="more_results" id="pager" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '''<table><tr><td class="class_name">APROBACIÓN DE ORDENANZA</td>
          <td class="class_folderCode">EXP-2</td><td class="class_folderName">Normativa</td>
          <td class="class_boardCategory">Normativa</td><td class="class_description">Ordenanza</td>
          <td class="class_dateFrom">03/12/2026</td></tr></table>'''
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(board, fetch=fake_fetch, sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["titulo"], "CONVOCATORIA EMPLEO")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(result.anuncios[1]["categoria"], "Normativa")


if __name__ == "__main__":
    unittest.main()
