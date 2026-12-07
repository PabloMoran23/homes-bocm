import unittest
from municipio.adapters.carcar import CarcarAyuntamientoAdapter, parse_listing, parse_planning


def listing(rows, pages=1):
    options = ''.join(f'<option value="{i}"{" selected=\"selected\"" if i == 0 else ""}>Página {i + 1} de {pages}</option>' for i in range(pages))
    trs = ''.join(
        f'<tr><td><a href="https://sedeelectronica.carcar.es/tablondeanuncios/anuncio.aspx?id={key}" title="Haga clic aquí para ver el anuncio"><img alt="{title}"></a></td><td>{dates}</td><td>{title}</td></tr>'
        for key, title, dates in rows
    )
    return f'<form><table>{trs}</table><select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select></form>'


class Response:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.visited = []

    def get(self, url, **kwargs):
        self.visited.append(('GET', url))
        if 'anuncio.aspx' in url:
            ident = url.split('id=')[1]
            return Response(f'<main>Expuesto actualmente desde el día 04/06/2026 Código de anuncio: {ident} Sello de tiempo 04/06/2026 10:25 <a href="https://sedeelectronica.carcar.es/tablondeanuncios/documento.aspx?id=77&amp;modo=guardar">PDF</a></main>')
        if 'pub=false' in url:
            return Response(listing([('100', 'CONVOCATORIA OFICIAL DE EMPLEO', '01/06/2026 - 15/06/2026'), ('101', 'APROBACIÓN DE CUENTAS', '02/06/2026 - 16/06/2026')], 2))
        return Response(listing([('99', 'BANDO MUNICIPAL', '03/06/2026 - 17/06/2026')]))

    def post(self, url, data, **kwargs):
        index = data['ctl00$ctl00$cphM$cph$ddlPaginaAnuncios']
        self.visited.append(('POST', index))
        return Response(listing([('102', 'ANUNCIO DE SUBVENCIÓN', '05/06/2026 - 20/06/2026')], 2))


class CarcarAdapterTests(unittest.TestCase):
    def test_listing_dates_and_archive_pagination(self):
        rows, page_count = parse_listing(
            listing([('501', 'Convocatoria de empleo', '01/02/2026 - 15/02/2026')], pages=3),
            'https://sedeelectronica.carcar.es/tablondeanuncios/default.aspx?pub=false',
        )
        self.assertEqual(page_count, 3)
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-02-01')
        self.assertEqual(rows[0]['fecha_fin'], '2026-02-15')
        self.assertIn('anuncio.aspx?id=501', rows[0]['url'])

        adapter = CarcarAyuntamientoAdapter('carcar')
        adapter.session = FakeSession()
        result = adapter.read_anuncios('https://sedeelectronica.carcar.es/tablondeanuncios/default.aspx')
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)  # current list + both archive pages
        self.assertEqual({row['documento_id'] for row in result.anuncios}, {'99', '100', '101', '102'})
        employment = next(row for row in result.anuncios if row['documento_id'] == '100')
        self.assertEqual(employment['titulo'], 'CONVOCATORIA OFICIAL DE EMPLEO')
        self.assertEqual(employment['fecha_publicacion'], '2026-06-01')
        self.assertEqual(employment['fecha_fin'], '2026-06-15')
        self.assertEqual(employment['fecha_sello_publicacion'], '2026-06-04')
        self.assertEqual(employment['hora_sello_publicacion'], '10:25')
        self.assertEqual(employment['adjuntos'][0]['url'], 'https://sedeelectronica.carcar.es/tablondeanuncios/documento.aspx?id=77&modo=guardar')

    def test_verified_planning_record_keeps_explicit_date_and_documents(self):
        html = '''<h1>Plan General Municipal</h1><p>Plan General Municipal del año 2018. Aprobación Definitiva mediante O.F. 55E/2018, 10 de mayo</p><a href="https://www.carcar.es/wp-content/uploads/2019/01/pgm.pdf">Normativa</a>'''
        row = parse_planning(html)[0]
        self.assertEqual(row['fecha_aprob'], '2018-05-10')
        self.assertIsNone(row['lat'])
        self.assertEqual(row['documentos'][0]['url'], 'https://www.carcar.es/wp-content/uploads/2019/01/pgm.pdf')
        with self.assertRaises(ValueError):
            parse_planning('<p>Plan General Municipal del año 2018</p>')


if __name__ == '__main__':
    unittest.main()
