import unittest
from urllib.parse import urlparse

from municipio.adapters.los_navalucillos import (
    ARCHIVE_URL, BOARD, CURRENT_URL, LosNavalucillosAyuntamientoAdapter,
    parse_detail, parse_list,
)


def listing(rows):
    return '<table class="gridview"><tr><th>Fecha</th><th>Anuncio</th></tr>' + ''.join(
        f'<tr><td></td><td>01/02/2026 - 03/02/2026</td><td><a href="{BOARD}anuncio.aspx?id={n}"><img alt="{title}"></a></td></tr>'
        for n, title in rows
    ) + '</table>'


class LosNavalucillosParserTests(unittest.TestCase):
    def test_notice_dates_links_and_non_urbanism_are_preserved(self):
        html = listing([('70001', 'Bando de corte de agua')])
        row, = parse_list(html, CURRENT_URL)
        self.assertEqual(row['titulo'], 'Bando de corte de agua')
        self.assertEqual(row['fecha_publicacion'], '2026-02-01')
        self.assertEqual(row['fecha_fin'], '2026-02-03')
        self.assertEqual(row['url'], BOARD + 'anuncio.aspx?id=70001')
        detail = '<div>Expuesto anteriormente desde el día 01/02/2026 al 03/02/2026 Código de anuncio: 70001</div><a href="documento.aspx?id=9&modo=guardar">PDF</a>'
        parsed = parse_detail(detail, row)
        self.assertEqual(parsed['expediente'], '70001')
        self.assertEqual(parsed['adjuntos'][0]['titulo'], 'PDF')
        self.assertTrue(parsed['adjuntos'][0]['url'].startswith('https://'))

    def test_reads_current_and_published_archive_as_deduplicated_pages(self):
        class Response:
            def __init__(self, url, text):
                self.url, self.text = url, text
            def raise_for_status(self):
                pass
        class Session:
            def __init__(self):
                self.headers = {}
                self.urls = []
            def get(self, url, timeout):
                self.urls.append(url)
                if 'anuncio.aspx?id=' in url:
                    return Response(url, '<div>Expuesto anteriormente desde el día 01/02/2026 al 03/02/2026 Código de anuncio: 70001</div>')
                if 'pub=false' in url:
                    archive = listing([('70001', 'Bando de corte de agua')])
                    archive += '<select name="ctl00$ctl00$cphM$cph$ddlAño"><option value="2025">2025</option><option value="2026">2026</option></select>'
                    archive += '<input type="hidden" name="__VIEWSTATE" value="state">'
                    return Response(url, archive)
                return Response(url, listing([('70001', 'Bando de corte de agua')]))
            def post(self, url, data, timeout):
                self.urls.append(f'{url}&year={data["ctl00$ctl00$cphM$cph$ddlAño"]}')
                if data['ctl00$ctl00$cphM$cph$ddlAño'] == '2026':
                    return Response(url, listing([('70001', 'Bando de corte de agua'), ('70002', 'Ordenanza de limpieza')]))
                return Response(url, '<div>No se han encontrado anuncios</div>')
        adapter = LosNavalucillosAyuntamientoAdapter('los-navalucillos')
        session = Session()
        import unittest.mock
        with unittest.mock.patch('municipio.adapters.los_navalucillos.requests.Session', return_value=session):
            result = adapter.read_anuncios(BOARD)
        self.assertEqual(session.urls[:2], [CURRENT_URL, ARCHIVE_URL])
        self.assertIn(ARCHIVE_URL + '&year=2025', session.urls)
        self.assertIn(ARCHIVE_URL + '&year=2026', session.urls)
        self.assertEqual({r['documento_id'] for r in result.anuncios}, {'70001', '70002'})
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)


if __name__ == '__main__':
    unittest.main()
