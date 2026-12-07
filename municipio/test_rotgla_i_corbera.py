import unittest

from municipio.adapters.rotgla_i_corbera import parse_notice_detail, parse_notice_list


class RotglaNoticeParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '''<table><tr><td>12/02/2025 - 28/02/2025</td><td><a href="anuncio.aspx?id=123">Acta del proceso selectivo</a></td></tr></table>'''
        rows = parse_notice_list(page, 'https://rotglaicorbera.sede.dival.es/tablondeanuncios/')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Acta del proceso selectivo')
        self.assertEqual(rows[0]['fecha_publicacion'], '2025-02-12')
        self.assertEqual(rows[0]['fecha_fin'], '2025-02-28')

    def test_multiple_pages_are_parsed_and_ids_stable(self):
        page1 = '<tr><td>01/01/2025 - 10/01/2025</td><td><a href="anuncio.aspx?id=1">Aviso uno</a></td></tr>'
        page2 = '<tr><td>02/01/2025 - 11/01/2025</td><td><a href="anuncio.aspx?id=2">Oferta pública</a></td></tr>'
        a = parse_notice_list(page1, 'https://rotglaicorbera.sede.dival.es/tablondeanuncios/')
        b = parse_notice_list(page2, 'https://rotglaicorbera.sede.dival.es/tablondeanuncios/')
        self.assertEqual([x['titulo'] for x in a + b], ['Aviso uno', 'Oferta pública'])
        self.assertNotEqual(a[0]['id'], b[0]['id'])
        self.assertEqual(a[0]['id'], parse_notice_list(page1, 'https://rotglaicorbera.sede.dival.es/tablondeanuncios/')[0]['id'])

    def test_detail_keeps_attachment_link_and_explicit_seal_date(self):
        detail = '''<div class="adjunto-titulo">Bases del proceso</div><a href="documento.aspx?id=7&amp;modo=guardar">Descargar fichero adjunto</a><span>17/11/2026 11:01</span>'''
        row = {'url': 'https://rotglaicorbera.sede.dival.es/tablondeanuncios/anuncio.aspx?id=7', 'titulo': 'Bases'}
        parsed = parse_notice_detail(detail, row)
        self.assertEqual(parsed['adjuntos'], [{'titulo': 'Bases del proceso', 'url': 'https://rotglaicorbera.sede.dival.es/tablondeanuncios/documento.aspx?id=7&modo=guardar'}])
        self.assertEqual(parsed['fecha_documento'], '2026-11-17')


if __name__ == '__main__':
    unittest.main()
