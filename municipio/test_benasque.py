import unittest
from unittest.mock import Mock

from municipio.adapters.benasque import BenasqueAyuntamientoAdapter, parse_detail, parse_listing


def listing(ids, page_options=None):
    options = ''.join(f'<option value="{n}">Página {int(n)+1}</option>' for n in (page_options or []))
    rows = ''.join(
        f'<tbody><tr><td></td><td>12/03/2026 - 20/03/2026</td><td>Convocatoria de pleno {i}</td>'
        f'<td><a href="https://benasque.sedipualba.es/tablondeanuncios/anuncio.aspx?id={i}">aviso</a></td></tr></tbody>'
        for i in ids
    )
    return f'<form><input type="hidden" name="__VIEWSTATE" value="state"></form><select id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios">{options}</select><table class="gridview">{rows}</table>'


class BenasqueAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_dates_and_stable_id(self):
        html = listing([731])
        records = parse_listing(html, 'https://benasque.sedipualba.es/tablondeanuncios/default.aspx')
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['id'], 'benasque-sedipualba-731')
        self.assertEqual(records[0]['titulo'], 'Convocatoria de pleno 731')
        self.assertEqual(records[0]['fecha_publicacion'], '2026-03-12')
        self.assertEqual(records[0]['fecha_fin'], '2026-03-20')

    def test_archive_pagination_visits_each_exposed_page(self):
        first = listing([1], ['0', '1'])
        second = listing([2], ['0', '1'])
        response1, response2 = Mock(text=first), Mock(text=second)
        response1.raise_for_status = Mock()
        response2.raise_for_status = Mock()
        session = Mock()
        session.get.return_value = response1
        session.post.return_value = response2
        rows, clicks, truncated = BenasqueAyuntamientoAdapter._read_pages(
            session, 'https://benasque.sedipualba.es/tablondeanuncios/default.aspx?pub=false', 'archive'
        )
        self.assertEqual([row['documento_id'] for row in rows], ['1', '2'])
        self.assertEqual(clicks, 1)
        self.assertFalse(truncated)
        self.assertEqual(session.post.call_count, 1)
        self.assertEqual(session.post.call_args.kwargs['data']['ctl00$ctl00$cphM$cph$ddlPaginaAnuncios'], '1')

    def test_detail_attaches_official_documents_and_preserves_title(self):
        html = '''<div id="contenido"><div class="fechas-exposicion">Expuesto actualmente desde el día 12/03/2026</div>
        <h2>Campaña de donación de sangre</h2><a href="documento.aspx?id=54&amp;modo=guardar">Convocatoria</a></div>'''
        rec = parse_detail(html, {}, 'https://benasque.sedipualba.es/tablondeanuncios/anuncio.aspx?id=1')
        self.assertEqual(rec['titulo'], 'Campaña de donación de sangre')
        self.assertEqual(rec['fecha_publicacion'], '2026-03-12')
        self.assertEqual(rec['adjuntos'][0]['url'], 'https://benasque.sedipualba.es/tablondeanuncios/documento.aspx?id=54&modo=guardar')


if __name__ == '__main__':
    unittest.main()
