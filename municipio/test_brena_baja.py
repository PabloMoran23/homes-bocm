import unittest

from municipio.adapters.brena_baja import parse_planning
from municipio.gestiona_board import parse_rows, read_board


class BrenaBajaParserTests(unittest.TestCase):
    def test_planning_inventory_has_stable_document_urls(self):
        html = '''<a href="https://www.dropbox.com/s/a/normas.pdf">Normas urbanísticas</a>
                  <a href="https://example.org/no.pdf">Otros</a>'''
        rows = parse_planning(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Normas urbanísticas")
        self.assertEqual(rows[0]["url"], "https://www.dropbox.com/s/a/normas.pdf")
        self.assertEqual(rows[0]["id"], parse_planning(html)[0]["id"])

    def test_non_urbanism_notice_is_kept(self):
        page = '''<table><tr><td class="class_name"><a href="https://bbaja.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111">Convocatoria de empleo</a></td><td class="class_boardCategory">Personal</td></tr></table>'''
        rows = parse_rows(page, "https://bbaja.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["categoria"], "Personal")

    def test_reader_follows_more_results_page(self):
        first = '''<table><tr><td class="class_name"><a href="/preview-document/11111111-1111-1111-1111-111111111111">Bando vecinal</a></td></tr></table>
                   <div id="pager" class="more_results"><a onclick="wicketAjaxGet('../?next')">Más</a></div>'''
        second = '''<ajax-response><component id="rows"><![CDATA[<table><tr><td class="class_name"><a href="/preview-document/22222222-2222-2222-2222-222222222222">Subvención</a></td></tr></table>]]></component></ajax-response>'''
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://bbaja.sedelectronica.es/board/", max_clicks=1,
                            delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Bando vecinal", "Subvención"])
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
