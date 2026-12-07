import unittest

from municipio.adapters.ayerbe import AyerbeAyuntamientoAdapter, parse_listing


def listing(page, total=2):
    options = ''.join(f'<option value="{n}">Página {n + 1} de {total}</option>' for n in range(total))
    return f'''<html><select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select>
    <table><tr><td><a href="https://ayerbe.sedipualba.es/tablondeanuncios/anuncio.aspx?id={page + 10}">Ficha</a></td>
    <td><span>{page + 1:02d}/01/2026 - 20/01/2026</span></td><td>Aviso {page}</td></tr></table></html>'''


class AyerbeParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_dates(self):
        rows, _ = parse_listing(listing(0), 'https://ayerbe.sedipualba.es/tablondeanuncios/default.aspx?pub=false')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Aviso 0')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-01-01')
        self.assertEqual(rows[0]['fecha_fin'], '2026-01-20')

    def test_archive_pagination_exposes_each_page_and_postback_selects_page(self):
        rows, pages = parse_listing(listing(0, 3), 'https://ayerbe.sedipualba.es/tablondeanuncios/default.aspx?pub=false')
        self.assertEqual([r['id'] for r in rows], ['ayerbe-sedipualba-10'])
        self.assertEqual(pages, [0, 1, 2])

        class Response:
            url = 'https://ayerbe.sedipualba.es/tablondeanuncios/default.aspx?pub=false'
            text = listing(1, 3)
            def raise_for_status(self):
                pass

        class Session:
            def post(self, url, data, **kwargs):
                self.data = data
                return Response()

        session = Session()
        html = listing(0, 3)
        body = AyerbeAyuntamientoAdapter._post_page(session, Response.url, 1, html)
        next_rows, _ = parse_listing(body, Response.url)
        self.assertEqual(next_rows[0]['id'], 'ayerbe-sedipualba-11')
        self.assertEqual(session.data['ctl00$ctl00$cphM$cph$ddlPaginaAnuncios'], '1')


if __name__ == '__main__':
    unittest.main()
