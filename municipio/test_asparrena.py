import unittest
from municipio.adapters.asparrena import parse_page


def notice(docid, title, date, office='ALCALDIA'):
    return f'''<script>listaJS[0] = ['{docid}', 'ref', '', '', '{title}', '', '{date}', '', '', '{office}', '', 'EXP-{docid}', ''];</script>'''


class AsparrenaParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        rows = parse_page(notice('701', 'Convocatoria de empleo público', '03/04/2025 09:30'))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Convocatoria de empleo público')
        self.assertEqual(rows[0]['fecha_publicacion'], '2025-04-03')
        self.assertEqual(rows[0]['expediente'], 'EXP-701')

    def test_multiple_pages_are_unioned_without_duplicates(self):
        pages = [parse_page(notice('701', 'Aviso general', '03/04/2025 09:30')),
                 parse_page(notice('702', 'Aprobación de ordenanza', '04/04/2025 10:00'))]
        union = {row['id']: row for page in pages for row in page}
        self.assertEqual(len(union), 2)
        self.assertNotEqual(*union.keys())

    def test_undocumented_dates_remain_empty(self):
        row = parse_page(notice('703', 'Aviso', ''))[0]
        self.assertIsNone(row['fecha_publicacion'])


if __name__ == '__main__':
    unittest.main()
