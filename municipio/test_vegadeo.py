import unittest

from municipio.adapters.vegadeo import BOARD, parse_list, read_board


def listing(page, ids):
    options = ''.join(f'<option value="{n}" {"selected" if n == page else ""}>Página {n+1} de 2</option>' for n in range(2))
    rows = ''.join(f'<tr class="clickable"><td><a href="anuncio.aspx?id={i}">Ficha</a></td><td>12/02/2026 - 20/02/2026</td><td>Aviso municipal {i}</td></tr>' for i in ids)
    return f'''<form id="aspnetForm" action="./"><input type="hidden" name="__VIEWSTATE" value="v{page}">
    <select name="ctl00$ctl00$cphM$cph$ddlArea"><option value="12">Ayuntamiento de Vegadeo</option></select>
    <select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select>{rows}</form>'''


class Response:
    def __init__(self, text, url): self.text, self.url = text, url
    def raise_for_status(self): pass


class FakeSession:
    def __init__(self): self.headers = {}; self.posts = 0
    def get(self, url, timeout):
        if 'anuncio.aspx' in url:
            i = url.rsplit('=', 1)[-1]
            return Response(f'<h1>Aviso municipal {i}</h1><p>Código de anuncio: {i}</p><p>AYUNTAMIENTO DE VEGADEO</p><p>Sello de tiempo 12/02/2026</p>', url)
        if 'pub=false' in url:
            return Response(listing(0, []).replace('</form>', '<select name="ctl00$ctl00$cphM$cph$ddlAño"><option value="">Todos</option></select></form>'), url)
        return Response(listing(0, []), BOARD)
    def post(self, url, data, timeout):
        self.posts += 1
        page = int(data['ctl00$ctl00$cphM$cph$ddlPaginaAnuncios'])
        return Response(listing(page, [100 + page]), BOARD)


class VegadeoTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_explicit_dates(self):
        rows, pages, _ = parse_list(listing(0, [100]), BOARD)
        self.assertEqual(pages, 2)
        self.assertEqual(rows[0]['titulo'], 'Aviso municipal 100')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-02-12')
        self.assertEqual(rows[0]['fecha_fin'], '2026-02-20')
        self.assertTrue(rows[0]['url'].startswith('https://'))

    def test_reader_visits_each_page_and_returns_both_notices(self):
        session = FakeSession()
        result = read_board(BOARD, session=session)
        self.assertEqual(session.posts, 2)
        self.assertFalse(result.truncated)
        self.assertEqual([x['documento_id'] for x in result.anuncios], ['100', '101'])
        self.assertEqual(result.clicks, 2)


if __name__ == '__main__':
    unittest.main()
