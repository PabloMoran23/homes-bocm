import unittest
from municipio.adapters.iza import parse_list

class IzaParserTests(unittest.TestCase):
    def test_non_urban_notice_and_explicit_dates(self):
        html = '''<table class="gridview"><tr><th>Fecha</th><th>Anuncio</th></tr><tr><td>04/03/2026 - 20/03/2026</td><td><a href="anuncio.aspx?id=42">Convocatoria de empleo público</a></td></tr></table>'''
        rows, nxt = parse_list(html, 'https://sedeelectronica.municipiodeiza.es/tablondeanuncios/default.aspx')
        self.assertIsNone(nxt)
        self.assertEqual(rows[0]['titulo'], 'Convocatoria de empleo público')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-03-04')
        self.assertEqual(rows[0]['fecha_fin'], '2026-03-20')

    def test_pagination(self):
        html = '''<table class="gridview"><tr><td>01/02/2026</td><td><a href="anuncio.aspx?id=1">Aviso</a></td></tr></table><a href="default.aspx?page=2">Siguiente</a>'''
        rows, nxt = parse_list(html, 'https://sedeelectronica.municipiodeiza.es/tablondeanuncios/default.aspx')
        self.assertEqual(len(rows), 1)
        self.assertEqual(nxt, 'https://sedeelectronica.municipiodeiza.es/tablondeanuncios/default.aspx?page=2')

if __name__ == '__main__': unittest.main()
