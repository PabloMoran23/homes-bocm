import unittest

from municipio.adapters.antzuola import parse_notices


class AntzuolaParserTests(unittest.TestCase):
    def test_non_urbanism_employment_notice(self):
        html = '''<table><tr class="clickable-row"><td><a href="/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/6277/0/11/ver">Alguacil-Notificador/a (1 Plaza)</a></td></tr></table>'''
        rows = parse_notices(html, "https://udal.egoitza.gipuzkoa.eus/list", source="empleo")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Ofertas de empleo")
        self.assertEqual(rows[0]["url"], "https://udal.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/6277/0/11/ver")

    def test_multiple_pages_are_parsed_and_deduplicable(self):
        one = '<tr class="clickable-row"><td><a href="/notice/1">Aviso A</a></td></tr>'
        two = '<tr class="clickable-row"><td><a href="/notice/2">Aviso B</a></td></tr>'
        a = parse_notices(one, "https://udal.egoitza.gipuzkoa.eus/list?page=1", source="exposicion")
        b = parse_notices(two, "https://udal.egoitza.gipuzkoa.eus/list?page=2", source="exposicion")
        union = {row["id"]: row for row in a + b}
        self.assertEqual(len(union), 2)
        self.assertNotEqual(a[0]["id"], b[0]["id"])


if __name__ == "__main__":
    unittest.main()
