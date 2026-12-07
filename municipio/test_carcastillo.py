import unittest

from municipio.gestiona_board import read_board


def _row(doc_id, title, date):
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class CarcastilloBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_metadata(self):
        page = '<table>' + _row('11111111-1111-1111-1111-111111111111', 'Lista de candidatos a jurado', '13/01/2025') + '</table>'
        from municipio.gestiona_board import parse_rows
        rows = parse_rows(page, 'https://carcastillo.sedelectronica.es/board/')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Lista de candidatos a jurado')
        self.assertEqual(rows[0]['fecha_publicacion'], '2025-01-13')
        self.assertEqual(rows[0]['categoria'], 'Anuncios')
        self.assertEqual(rows[0]['procedimiento'], 'Procedimiento Genérico')
        self.assertIn('/preview-document/', rows[0]['url'])

    def test_follows_more_results_page(self):
        first = '<table>' + _row('11111111-1111-1111-1111-111111111111', 'Aviso general', '13/01/2025') + '</table>' + '''<a id="pager" class="more_results" onclick="wicketAjaxGet('/next')">Más</a>'''
        second = '<table>' + _row('22222222-2222-2222-2222-222222222222', 'Ordenanza municipal', '14/01/2025') + '</table>' + '''<a id="pager2" class="more_results" onclick="wicketAjaxGet('/last')">Más</a>'''
        last = '''<ajax-response><component id="pager2"><![CDATA[<div id="pager2" style="display:none"></div>]]></component></ajax-response>'''
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return (first, second, last)[len(calls) - 1]

        result = read_board('https://carcastillo.sedelectronica.es/board/', delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 3)


if __name__ == '__main__':
    unittest.main()
