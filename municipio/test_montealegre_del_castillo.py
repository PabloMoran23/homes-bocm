import unittest
from unittest.mock import patch
from urllib.parse import parse_qs

from municipio.adapters.montealegre_del_castillo import MontealegreDelCastilloAdapter, parse_list


def listing(page, total=2):
    options=''.join(f'<option value="{i}">Página {i+1} de {total}</option>' for i in range(total))
    return f'''<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select>
    <table><tbody><tr class="click-to-seleccionar"><td><a href="https://montealegredelcastillo.sedipualba.es/tablondeanuncios/anuncio.aspx?id={page+1}">ver</a></td><td><span id="ctl00_ctl00_cphM_cph_repAnuncios_ctl0_lblFecha">03/10/2018 - 30/12/2018</span></td><td>BASES Y CONVOCATORIA AYUDAS ASOCIACIONES 2018</td></tr></tbody></table>'''


class MontealegreParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_title_dates_and_stable_source_id(self):
        rows, pages = parse_list(listing(1))
        self.assertEqual(pages, ['0', '1'])
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['titulo'], 'BASES Y CONVOCATORIA AYUDAS ASOCIACIONES 2018')
        self.assertEqual(row['fecha_publicacion'], '2018-10-03')
        self.assertEqual(row['fecha_fin'], '2018-12-30')
        self.assertEqual(row['id'], 'sedipualba-montealegre-2')

    def test_pagination_selector_exposes_every_page(self):
        _, pages = parse_list(listing(0, total=3))
        self.assertEqual(pages, ['0', '1', '2'])

    def test_reader_posts_to_second_page_and_unions_it(self):
        first = listing(0)
        hidden = '<input type="hidden" name="__VIEWSTATE" value="fixture" />'
        class Response:
            headers = type('Headers', (), {'get_content_charset': lambda self: 'utf-8'})()
            def __init__(self, body): self.body=body
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def read(self,limit): return self.body.encode()
        class Opener:
            def __init__(self): self.posts=[]
            def open(self,request,timeout):
                if request.data:
                    values=parse_qs(request.data.decode()); self.posts.append(values)
                    return Response(listing(1))
                url=request.full_url
                if url.endswith('tablon_rss.aspx'): return Response('<rss><channel/></rss>')
                if 'anuncio.aspx?id=' in url: return Response('<html></html>')
                if 'pub=false' in url: return Response(listing(9,total=1))
                return Response(first+hidden)
        opener=Opener()
        with patch('municipio.adapters.montealegre_del_castillo.build_opener',return_value=opener):
            result=MontealegreDelCastilloAdapter('montealegre-del-castillo').read_anuncios('https://montealegredelcastillo.sedipualba.es/tablondeanuncios/default.aspx')
        self.assertEqual(len(result.anuncios),3)
        self.assertEqual(result.clicks,1)
        self.assertEqual(opener.posts[0]['ctl00$ctl00$cphM$cph$ddlPaginaAnuncios'],['1'])


if __name__ == '__main__':
    unittest.main()
