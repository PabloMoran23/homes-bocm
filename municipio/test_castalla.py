import unittest

from municipio.adapters.castalla import parse_board_page


def row(doc_id, title, dates):
    return f'''<table id="table1"><tr><td><a href="javascript:abrir('x')">PDF</a></td>
    <td>{title}</td><td>Periodo: {dates}</td>
    <td><a href="./Tablon.do?action=verAnuncio&id={doc_id}">info</a></td></tr></table>'''


class CastallaBoardParserTests(unittest.TestCase):
    def test_captures_non_urbanism_notice_and_explicit_dates(self):
        html = row('A1B2', 'Convocatoria de empleo público', '02/03/2026 - 30/03/2026')
        records, _ = parse_board_page(html, 'https://carpeta.castalla.org/eAdmin/Tablon.do?action=verAnuncios')
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['titulo'], 'Convocatoria de empleo público')
        self.assertEqual(records[0]['fecha_publicacion'], '2026-03-02')
        self.assertEqual(records[0]['fecha_fin'], '2026-03-30')
        self.assertEqual(records[0]['id'], 'castalla-tablon-a1b2')

    def test_discovers_next_page(self):
        html = row('C3D4', 'Bando municipal', '01/04/2026 - 30/04/2026') + '<a rel="next" href="?action=verAnuncios&amp;page=2">Siguiente</a>'
        records, pages = parse_board_page(html, 'https://carpeta.castalla.org/eAdmin/Tablon.do?action=verAnuncios')
        self.assertEqual(len(records), 1)
        self.assertEqual(pages, ['https://carpeta.castalla.org/eAdmin/Tablon.do?action=verAnuncios&page=2'])


if __name__ == '__main__':
    unittest.main()
