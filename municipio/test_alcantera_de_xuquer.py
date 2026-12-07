import unittest

from municipio.adapters.alcantera_de_xuquer import parse_list


class AlcanteraBoardParserTests(unittest.TestCase):
    def test_non_urban_notice_is_captured_without_category_filter(self):
        html = '''<h2>Anuncios publicados</h2><table class="tabla gridview"><tr>
        <td><a href="/tablondeanuncios/anuncio.aspx?id=12"><img alt="Convocatoria de empleo"/></a></td>
        <td>02/03/2026 - 20/03/2026</td><td>Convocatoria de empleo público</td></tr></table>'''
        rows, next_page, empty = parse_list(html, "https://alcanteradexuquer.sede.dival.es/tablondeanuncios/default.aspx")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-02")
        self.assertIsNone(next_page)
        self.assertFalse(empty)

    def test_follows_official_next_page(self):
        html = '''<h2>Anuncios publicados</h2><table class="tabla gridview"><tr>
        <td><a href="anuncio.aspx?id=13">Ver</a></td><td>04/03/2026</td><td>Edicto de exposición pública</td></tr></table>
        <a rel="next" href="default.aspx?page=2">Siguiente</a>'''
        rows, next_page, _ = parse_list(html, "https://alcanteradexuquer.sede.dival.es/tablondeanuncios/default.aspx")
        self.assertEqual(rows[0]["documento_id"], "13")
        self.assertEqual(next_page, "https://alcanteradexuquer.sede.dival.es/tablondeanuncios/default.aspx?page=2")


if __name__ == "__main__":
    unittest.main()
