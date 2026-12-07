import unittest
from municipio.adapters.mendigorria import BOARD, parse_list

class MendigorriaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_dates(self):
        html='''<table><tr class="clickable"><td><a href="anuncio.aspx?id=21" title="Vacunación antirrábica"><img alt="Vacunación antirrábica"></a></td><td>07/10/2026 - 07/12/2026</td></tr></table>'''
        rows=parse_list(html,BOARD)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['titulo'],'Vacunación antirrábica')
        self.assertEqual(rows[0]['fecha_publicacion'],'2026-10-07')
        self.assertEqual(rows[0]['fecha_fin'],'2026-12-07')

    def test_multiple_pages_are_parsed_as_union_inputs(self):
        page1='<tr class="clickable"><td><a href="anuncio.aspx?id=1" title="Aviso A"></a></td><td>01/01/2026</td></tr>'
        page2='<tr class="clickable"><td><a href="anuncio.aspx?id=2" title="Aviso B"></a></td><td>02/01/2026 - 03/01/2026</td></tr>'
        combined={r['id']:r for page in (page1,page2) for r in parse_list(page,BOARD)}
        self.assertEqual(set(combined),{'mendigorria-sedipualba-1','mendigorria-sedipualba-2'})

if __name__ == '__main__': unittest.main()
