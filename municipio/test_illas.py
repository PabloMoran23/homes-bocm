import unittest
from municipio.adapters.illas import parse_board, union_pages

class IllasBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_dates_and_stable_id(self):
        page = '''<table><tr><th>Fecha</th><th>Anuncio</th></tr>
        <tr><td>21/10/2026 - 22/12/2026</td><td><a href="anuncio.aspx?id=4720">Anuncio de contratación de operario de servicios múltiples</a></td></tr></table>'''
        rows = parse_board(page, 'https://illas.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Anuncio de contratación de operario de servicios múltiples')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-10-21')
        self.assertEqual(rows[0]['fecha_fin'], '2026-12-22')
        self.assertEqual(rows[0]['id'], 'illas-sedipualba-4720')

    def test_multiple_pages_are_unioned_and_deduplicated(self):
        first = '<table><tr><td>01/02/2026 - 05/02/2026</td><td><a href="anuncio.aspx?id=1">Aviso</a></td></tr></table>'
        second = '<table><tr><td>01/02/2026 - 05/02/2026</td><td><a href="anuncio.aspx?id=1">Aviso</a></td></tr><tr><td>03/02/2026</td><td><a href="anuncio.aspx?id=2">Norma municipal</a></td></tr></table>'
        rows = union_pages([('https://illas.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx', first), ('https://illas.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx?pagina=2', second)])
        self.assertEqual([r['documento_id'] for r in rows], ['1', '2'])

if __name__ == '__main__':
    unittest.main()
