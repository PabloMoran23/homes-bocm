import unittest

from municipio.gestiona_board import parse_rows, read_board


def row(doc, title, date, category='Anuncis'):
    return (f'<tr><td class="class_name">{title}</td>'
            f'<td class="class_folderCode">EXP-{doc}</td>'
            '<td class="class_folderName">Procediment genèric</td>'
            f'<td class="class_boardCategory">{category}</td>'
            '<td class="class_description">Publicació municipal</td>'
            f'<td class="class_dateFrom">{date}</td>'
            f'<td><a href="/preview-document/{doc}"></a></td></tr>')


class TivissaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = row('11111111-1111-4111-8111-111111111111', 'Llistat jurat popular', '28/03/2025')
        parsed = parse_rows(html, 'https://tivissa.eadministracio.cat/board/')
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]['titulo'], 'Llistat jurat popular')
        self.assertEqual(parsed[0]['fecha_publicacion'], '2025-03-28')
        self.assertEqual(parsed[0]['categoria'], 'Anuncis')

    def test_reader_follows_multiple_pages_and_deduplicates(self):
        first = '<table>' + row('11111111-1111-4111-8111-111111111111', 'Bando', '01/02/2025') + '</table>' + '<a class="more_results" id="more1" href="/ajax/2">wicketAjaxGet(\'/ajax/2\')</a>'
        second = '<ajax-response><component id="results"><![CDATA[' + '<table>' + row('22222222-2222-4222-8222-222222222222', 'Convocatoria empleo', '03/02/2025') + '</table>' + ']]></component></ajax-response>'
        def fetch(request):
            return first if request.full_url.endswith('/board/') else second
        result = read_board('https://tivissa.eadministracio.cat/board/', fetch=fetch, delay_s=0)
        self.assertEqual([x['titulo'] for x in result.anuncios], ['Bando', 'Convocatoria empleo'])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == '__main__':
    unittest.main()
