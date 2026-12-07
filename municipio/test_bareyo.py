import unittest

from municipio.gestiona_board import parse_rows, read_board


def row(doc_id, title, date):
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_dateFrom">{date}</td></tr>'''


class BareyoBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_absolute_document_url(self):
        html = row("11111111-1111-1111-1111-111111111111", "Bases concurso infantil", "25/11/2026")
        records = parse_rows(html, "https://bareyo.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Bases concurso infantil")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-11-25")
        self.assertEqual(records[0]["url"], "https://bareyo.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111")
        self.assertTrue(records[0]["id"].startswith("gestiona-"))

    def test_reads_more_than_one_page(self):
        first = row("11111111-1111-1111-1111-111111111111", "Notice one", "01/01/2026") + '''
        <div class="more_results" id="pager"><a wicketAjaxGet('/next')>Mostrar más</a></div>'''
        second = '<ajax-response>' + row("22222222-2222-2222-2222-222222222222", "Notice two", "02/01/2026") + '</ajax-response>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://bareyo.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
