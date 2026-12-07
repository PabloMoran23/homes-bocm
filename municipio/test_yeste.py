import unittest

from municipio.adapters.yeste import parse_board_list, parse_pau_register, parse_wp_archive


class YesteParserTests(unittest.TestCase):
    def test_keeps_non_urban_notice_from_general_board(self):
        html = '''<table class="tabla gridview"><tbody><tr>
        <td><a href="https://yeste.sedipualba.es/tablondeanuncios/anuncio.aspx?id=123">
        <img alt="Resolución aprobación bolsa administrativos"></a></td>
        <td><span>23/11/2026 - 30/01/2027</span></td><td>Bolsa</td>
        </tr></tbody></table>'''
        rows = parse_board_list(html, "https://yeste.sedipualba.es/tablondeanuncios/default.aspx")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Resolución aprobación bolsa administrativos")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-23")
        self.assertEqual(rows[0]["fecha_fin"], "2027-01-30")

    def test_follows_archive_pagination_link(self):
        first = '''<article id="post-1"><h2 class="entry-title"><a href="https://yeste.es/aviso/">Aviso público</a></h2>
        <time datetime="2026-05-04">4 mayo 2026</time></article>
        <nav class="navigation"><a class="next page-numbers" href="/category/anuncio/page/2/">Siguiente »</a></nav>'''
        second = '''<article id="post-2"><h2 class="entry-title"><a href="https://yeste.es/resolucion/">Resolución bolsa de empleo</a></h2>
        <time datetime="2021-01-20">20 enero 2021</time></article>'''
        first_rows, next_page = parse_wp_archive(first, "https://yeste.es/category/anuncio/")
        second_rows, final_page = parse_wp_archive(second, next_page)
        self.assertEqual(next_page, "https://yeste.es/category/anuncio/page/2/")
        self.assertEqual([r["titulo"] for r in first_rows + second_rows], ["Aviso público", "Resolución bolsa de empleo"])
        self.assertEqual(first_rows[0]["fecha_publicacion"], "2026-05-04")
        self.assertIsNone(final_page)

    def test_selects_yeste_from_regional_planning_register(self):
        html = '''<table class="views-table"><tr><th>Title</th></tr>
        <tr><td><a href="/registros/pau/pau-el-pinico">PAU "EL PINICO"</a></td>
        <td>Yeste</td><td>28/01/2020</td></tr>
        <tr><td><a href="/registros/pau/other">Another PAU</a></td>
        <td>Albacete</td><td>01/02/2020</td></tr></table>'''
        rows = parse_pau_register(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], 'PAU "EL PINICO"')
        self.assertEqual(rows[0]["fecha_aprob"], "2020-01-28")


if __name__ == "__main__":
    unittest.main()
