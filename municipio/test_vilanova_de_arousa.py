import unittest

from municipio.adapters.vilanova_de_arousa import parse_planning
from municipio.gestiona_board import parse_rows


class VilanovaAdapterTests(unittest.TestCase):
    def test_notice_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        page = '''<table><tr><td class="class_name"><a href="https://vilanovadearousa.sedelectronica.gal/preview-document/11111111-2222-3333-4444-555555555555">Convocatoria de emprego</a></td>
        <td class="class_folderCode">12/2026</td><td class="class_folderName">Emprego público</td>
        <td class="class_boardCategory">Anuncios</td><td class="class_description">Selección de persoal</td>
        <td class="class_dateFrom">02/12/2026</td></tr></table>'''
        rows = parse_rows(page, 'https://vilanovadearousa.sedelectronica.gal/board/')
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['titulo'], 'Convocatoria de emprego')
        self.assertEqual(row['categoria'], 'Anuncios')
        self.assertEqual(row['procedimiento'], 'Emprego público')
        self.assertEqual(row['expediente'], '12/2026')
        self.assertEqual(row['fecha_publicacion'], '2026-12-02')
        self.assertEqual(row['url'], 'https://vilanovadearousa.sedelectronica.gal/preview-document/11111111-2222-3333-4444-555555555555')
        self.assertTrue(row['id'].startswith('gestiona-'))

    def test_board_parser_reads_every_row_on_the_listing_page(self):
        page = '''<table>
        <tr><td class="class_name"><a href="/preview-document/11111111-2222-3333-4444-555555555555">Aviso de emprego</a></td><td class="class_dateFrom">02/12/2026</td></tr>
        <tr><td class="class_name"><a href="/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee">Aprobación presupuestaria</a></td><td class="class_dateFrom">26/11/2026</td></tr>
        </table>'''
        rows = parse_rows(page, 'https://vilanovadearousa.sedelectronica.gal/board/')
        self.assertEqual(len(rows), 2)
        self.assertNotEqual(rows[0]['id'], rows[1]['id'])

    def test_planning_parser_captures_explicit_current_plan_row(self):
        page = '''<table><thead><tr><th>INE</th><th>Concello</th><th>Figura</th><th>Data aprobación</th><th>Estado de adaptación</th></tr></thead>
        <tbody><tr><td>36061</td><td>Vilanova de Arousa</td><td>Normas subsidiarias de planeamento</td><td>1997-03-14</td><td>Planeamento xeral non adaptado á LOUG</td></tr></tbody></table>'''
        row, = parse_planning(page)
        self.assertEqual(row['fecha_aprob'], '1997-03-14')
        self.assertIsNone(row['geometry'])
        self.assertTrue(row['id'].startswith('vilanova-de-arousa-plan-'))


if __name__ == '__main__':
    unittest.main()
