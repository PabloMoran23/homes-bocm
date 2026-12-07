"""Parser tests for Sant Joan's planning feed and the shared notice reader."""
import unittest

from municipio.adapters.sant_joan import parse_planning_inventory
from municipio.gestiona_board import read_board


class SantJoanPlanningTests(unittest.TestCase):
    def test_inventory_keeps_official_planning_documents_without_inferred_dates(self):
        html = """
        <main>
          <a href="/sites/cilma_sant_joan/files/MP%20urb.pdf">MP de les NS de Sant Joan - Document urbanístic</a>
          <a href="https://example.org/not-planning.pdf">MP de les NS de Sant Joan - external</a>
          <a href="/sites/cilma_sant_joan/files/other.pdf">Anunci de feina</a>
        </main>
        """
        rows = parse_planning_inventory(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["url_documento"], "https://ajsantjoan.net/sites/cilma_sant_joan/files/MP%20urb.pdf")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertTrue(rows[0]["id"].startswith("sant-joan-plan-"))


class SantJoanSharedBoardTests(unittest.TestCase):
    @staticmethod
    def _row(doc_id: str, title: str) -> str:
        return f'''<tr><td class="class_name"><a href="https://santjoan.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
        <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
        <td class="class_boardCategory">Anuncis</td><td class="class_description">Publicació municipal</td>
        <td class="class_dateFrom">04/12/2026</td></tr>'''

    def test_non_urbanism_notice_is_kept(self):
        page = '<table>' + self._row("0fde0e41-d6b5-47c9-b8f4-c866c058fa53", "Acta Tribunal qualificador") + '</table>'
        result = read_board("https://santjoan.sedelectronica.es/board/", fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Acta Tribunal qualificador")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")

    def test_reader_follows_additional_page(self):
        first = '<table>' + self._row("0fde0e41-d6b5-47c9-b8f4-c866c058fa53", "Acta Tribunal qualificador") + '</table>'
        first += '''<a class="more_results" onclick="wicketAjaxGet('../?page=2',null,null)">Mostrar más</a>'''
        second = '<table>' + self._row("8f7332db-4716-44d3-863e-5c143d251268", "Convocatòria de Junta") + '</table>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://santjoan.sedelectronica.es/board/", fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Acta Tribunal qualificador", "Convocatòria de Junta"])


if __name__ == "__main__":
    unittest.main()
