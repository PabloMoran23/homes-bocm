import unittest

from municipio.adapters.villatuerta import ARCHIVE, BOARD, parse_listing


def row(doc_id, title, dates):
    return f'''<table><tr><td><a href="anuncio.aspx?id={doc_id}"><img alt="{title}"></a></td>
    <td>{dates}</td><td>{title}</td></tr></table>'''


class VillatuertaParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_dates(self):
        html = row('42', 'Bajas de oficio en el padrón municipal', '28/10/2026 - 31/12/2026')
        [notice] = parse_listing(html, BOARD)
        self.assertEqual(notice['titulo'], 'Bajas de oficio en el padrón municipal')
        self.assertEqual(notice['fecha_publicacion'], '2026-10-28')
        self.assertEqual(notice['fecha_fin'], '2026-12-31')
        self.assertEqual(notice['url'], 'https://sedeelectronica.villatuerta.es/tablondeanuncios/anuncio.aspx?id=42')

    def test_multiple_listing_pages_form_a_deduplicated_union(self):
        first = parse_listing(row('1', 'Bando municipal', '01/01/2026 - 10/01/2026'), BOARD)
        second = parse_listing(row('2', 'Ordenanza municipal', '02/01/2026 - 12/01/2026'), ARCHIVE)
        union = {item['id']: item for item in first + second}
        self.assertEqual(set(union), {'villatuerta-sedipualba-1', 'villatuerta-sedipualba-2'})


if __name__ == '__main__':
    unittest.main()
