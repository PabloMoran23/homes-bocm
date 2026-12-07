import unittest
from municipio.adapters.candamo import parse_list_page, parse_detail

class CandamoParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = '''<table><tr><td>03/12/2026 - 30/12/2026</td><td><a href="anuncio.aspx?id=10">Resolución bolsa de empleo</a></td></tr></table>'''
        rows, next_page = parse_list_page(html, 'https://candamo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['title'], 'Resolución bolsa de empleo')
        self.assertIsNone(next_page)

    def test_explicit_pagination_link(self):
        html = '''<a href="anuncio.aspx?id=10">Aviso municipal</a><a href="default.aspx?page=2">Siguiente</a>'''
        rows, next_page = parse_list_page(html, 'https://candamo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/')
        self.assertEqual(rows[0]['document_id'], '10')
        self.assertEqual(next_page, 'https://candamo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx?page=2')

    def test_detail_explicit_date_and_attachment(self):
        html = '''<h2>Acta municipal</h2><p>Expuesto actualmente desde el día 03/12/2026</p><p>Código de anuncio: 10</p><div class="adjunto" data-clickable-url="/docs/acta.pdf"><div class="adjunto-titulo">Acta firmada</div><a class="adjunto-descargar" href="/docs/acta.pdf?download=1">Descargar</a></div>'''
        row = parse_detail(html, 'https://candamo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/anuncio.aspx?id=10')
        self.assertEqual(row['fecha_publicacion'], '2026-12-03')
        self.assertEqual(row['adjuntos'][0]['url'], 'https://candamo.sedelectronica.e-ayuntamiento.es/docs/acta.pdf')

if __name__ == '__main__': unittest.main()
