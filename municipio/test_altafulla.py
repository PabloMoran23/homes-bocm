import unittest
from municipio.adapters.altafulla import parse_planning
from municipio.gestiona_board import read_board, parse_rows

class AltafullaAdapterTests(unittest.TestCase):
    def test_planning_inventory_has_stable_source_links(self):
        rows = parse_planning('<a href="/documents/2264907/1/poum.pdf">Projecte modificació POUM</a>')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['codigo_ine'], '43012')
        self.assertTrue(rows[0]['url'].startswith('https://seu-e.cat/'))
        self.assertIsNone(rows[0]['fecha_publicacion'])

    def test_board_keeps_non_urbanism_and_paginates(self):
        row1 = '<tr><td class="class_name">Anunci relació objectes perduts</td><td class="class_folderCode">A/1</td></tr>'
        row2 = '<tr><td class="class_name">Aprovació POUM</td><td class="class_folderCode">U/2</td></tr>'
        first = '<table>' + row1 + '</table><a class="more_results" id="more" onclick="wicketAjaxGet(\'/next\')">Més</a>'
        second = '<table>' + row2 + '</table>'
        calls = []
        def fetch(req):
            calls.append(req.full_url)
            return first if len(calls) == 1 else second
        result = read_board('https://altafulla.eadministracio.cat/board/', fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn('objectes perduts', result.anuncios[0]['titulo'])

if __name__ == '__main__': unittest.main()
