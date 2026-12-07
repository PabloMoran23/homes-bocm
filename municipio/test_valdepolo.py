import unittest

from municipio.adapters.valdepolo import ARCHIVE, parse_archive_page, parse_plau


class ValdepoloAdapterTests(unittest.TestCase):
    def test_archive_captures_non_urbanism_notice_and_follows_pages(self):
        first = '''<ul><li><a href="/_contenidos/tablon-de-anuncios/2018/BASES_BOLSA_EMPLEO.html">Bases de bolsa de empleo municipal</a>
        <span>Fecha de publicación: Thu May 17 00:00:00 CEST 2018</span></li></ul>
        <a href="?page=2">Siguiente »</a>'''
        second = '''<ul><li><a href="/_contenidos/tablon-de-anuncios/2018/PLAN.html">Modificación de las Normas Urbanísticas</a></li></ul>
        <a href="?page=3">Siguiente »</a>'''
        first_rows, next_pages = parse_archive_page(first, ARCHIVE)
        self.assertEqual(len(first_rows), 1)
        self.assertIn("empleo", first_rows[0]["titulo"].lower())
        self.assertEqual(first_rows[0]["fecha_publicacion"], "2018-05-17")
        self.assertEqual(next_pages, [ARCHIVE + "?page=2"])

        second_rows, following = parse_archive_page(second, next_pages[0])
        self.assertEqual(len(second_rows), 1)
        self.assertEqual(second_rows[0]["titulo"], "Modificación de las Normas Urbanísticas")
        self.assertEqual(following, [ARCHIVE + "?page=3"])

    def test_plau_records_dates_and_stable_document_ids(self):
        html = '''<html><body><h1>VALDEPOLO</h1><p>Código INE: 24180</p><table>
        <tr><td>PU</td><td>NUM</td><td>04/12/2015</td><td>28/05/2015</td>
        <td>MODIFICACIÓN Nº 3 DE LAS NUM</td><td><a href="/PlanPublica/ldoc_files.do?cDocId=292476">PDF</a></td></tr>
        </table></body></html>'''
        rows = parse_plau(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "valdepolo-plau-292476")
        self.assertEqual(rows[0]["fecha_publicacion"], "2015-12-04")
        self.assertEqual(rows[0]["fecha_acuerdo"], "2015-05-28")


if __name__ == "__main__":
    unittest.main()
