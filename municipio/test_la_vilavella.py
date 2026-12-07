import unittest

from municipio.gestiona_board import parse_rows, read_board


class LaVilavellaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '''<table><tr><td class="class_name"><a href="https://lavilavella.sedelectronica.es/preview-document/12345678-1234-1234-1234-123456789abc">Convocatoria de empleo público</a></td><td class="class_folderCode">12/2026</td><td class="class_folderName">Selecciones de Personal</td><td class="class_boardCategory">Empleo Público</td><td class="class_description">Bases del proceso</td><td class="class_dateFrom">02/12/2026</td></tr></table>'''
        rows = parse_rows(page, "https://lavilavella.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["expediente"], "12/2026")

    def test_multiple_board_pages_are_supported_by_shared_reader(self):
        first = '''<table><tr><td class="class_name"><a href="/preview-document/12345678-1234-1234-1234-123456789abc">Aviso general</a></td></tr></table><div id="id9" class="more_results" onclick="wicketAjaxGet('/next',null)"></div>'''
        second_row = '''<tr><td class="class_name"><a href="/preview-document/22345678-1234-1234-1234-123456789abc">Acta municipal</a></td></tr>'''
        response = ('<ajax-response><component id="id8"><![CDATA[' + second_row +
                    ']]></component><component id="id9">&lt;div id="id9" style="display:none"&gt;&lt;/div&gt;'
                    '</component></ajax-response>')

        def fetch(request):
            return first if request.full_url.endswith("/board/") else response

        result = read_board("https://lavilavella.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
