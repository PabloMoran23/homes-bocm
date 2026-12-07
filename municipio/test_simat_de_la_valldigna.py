import unittest
from municipio.adapters.simat_de_la_valldigna import parse_board

class SimatNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        page='''<table><tr><td><a href="https://simatdelavalldigna.sede.dival.es/tablondeanuncios/anuncio.aspx?id=42">Convocatòria borsa de treball</a></td><td>2/10/2026 - 20/10/2026</td></tr></table>'''
        rows=parse_board(page)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['titulo'],'Convocatòria borsa de treball')
        self.assertEqual(rows[0]['fecha_publicacion'],'2026-10-02')
    def test_all_rows_across_pages_union_by_stable_document_id(self):
        p1='<tr><td><a href="/tablondeanuncios/anuncio.aspx?id=1">Uno</a></td></tr>'
        p2='<tr><td><a href="/tablondeanuncios/anuncio.aspx?id=2">Dos</a></td></tr>'
        rows=parse_board(p1)+parse_board(p2)
        self.assertEqual([r['id'] for r in rows],['simat-anuncio-1','simat-anuncio-2'])
    def test_date_absence_is_not_invented(self):
        row=parse_board('<tr><td><a href="/tablondeanuncios/anuncio.aspx?id=3">Aviso</a></td></tr>')[0]
        self.assertIsNone(row['fecha_publicacion'])
