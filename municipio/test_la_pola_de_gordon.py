import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.la_pola_de_gordon import parse_planning


BOARD = 'https://aytolapoladegordon.sedelectronica.es/board/'


def row(doc_id, title, date, category='Anuncios'):
    return f'''<tr><td class="class_name"><a href="https://aytolapoladegordon.sedelectronica.es/preview-document/{doc_id}">{title}</a></td><td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td><td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td><td class="class_dateFrom">{date}</td></tr>'''


class GestionaBoardTests(unittest.TestCase):
    def test_reads_non_urban_notice_and_all_source_metadata(self):
        doc_id = '12345678-1234-1234-1234-123456789abc'
        result = read_board(BOARD, delay_s=0, fetch=lambda request: '<table>' + row(doc_id, 'Oferta de empleo público', '02/12/2026', 'Empleo') + '</table>')
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice['titulo'], 'Oferta de empleo público')
        self.assertEqual(notice['categoria'], 'Empleo')
        self.assertEqual(notice['procedimiento'], 'Procedimiento Genérico')
        self.assertEqual(notice['fecha_publicacion'], '2026-12-02')

    def test_follows_more_results_and_keeps_union(self):
        first = '<table>' + row('12345678-1234-1234-1234-123456789abc', 'Anuncio uno', '01/12/2026') + '</table><div class="more_results" id="pager">wicketAjaxGet(\'../?pageToken=next\')</div>'
        second = '<table>' + row('22345678-1234-1234-1234-123456789abc', 'Ordenanza dos', '30/11/2026', 'Normativa') + '</table>'
        calls = []
        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second
        result = read_board(BOARD, delay_s=0, fetch=fetch)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x['titulo'] for x in result.anuncios], ['Anuncio uno', 'Ordenanza dos'])

    def test_planning_list_preserves_documented_dates(self):
        html = '''<h1>POLA DE GORDÓN (LA) Código INE: 24114</h1>
        <table><tr><th>Libro</th><th>Instrumento</th><th>Fecha de publicación</th><th>Fecha de acuerdo</th><th>Título</th></tr>
        <tr><td>PU</td><td>NUM</td><td>30/09/2026</td><td>17/09/2026</td><td>Modificación de normas</td></tr></table>'''
        rows = parse_planning(html, 'https://servicios.jcyl.es/PlanPublica/list', public=True)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-09-30')
        self.assertEqual(rows[0]['fecha_acuerdo'], '2026-09-17')
        self.assertEqual(rows[0]['origen'], 'archivo_planeamiento_publico')


if __name__ == '__main__':
    unittest.main()
