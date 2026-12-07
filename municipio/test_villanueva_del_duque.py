import unittest

from bs4 import BeautifulSoup

from municipio.adapters.villanueva_del_duque import _has_pagination, parse_bando_page, parse_wordpress_bandos_page


class BandoMovilParserTests(unittest.TestCase):
    def page(self, identifier, title, description, date, category):
        return f'''
        <ul class="listcont"><li><a class="evento" title="{title}"
          href="web_widget.php?municipio=villanuevadelduque&amp;sec=Bando&amp;id={identifier}">
          <h6>{title}</h6><article><p>{description}</p></article>
          <div style="display:flex;justify-content: space-between"><span><p>{date}</p></span>
          <span><p>{category}</p></span></div></a></li></ul>'''

    def test_captures_non_urbanism_notice_and_original_category(self):
        html = self.page("88", "Corte de agua", "Aviso municipal del servicio de agua.", "2-Marzo-2026 09:15", "Avisos")
        rows = parse_bando_page(html, "https://www.bandomovil.com/web_widget.php?municipio=villanuevadelduque&pag=1")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Avisos")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-02")
        self.assertEqual(rows[0]["id"], "villanueva-del-duque-bandomovil-88")

    def test_parses_records_from_distinct_archive_pages(self):
        first = self.page("101", "Ordenanza", "Texto de prueba.", "1-Enero-2026 08:00", "Normativa")
        second = self.page("100", "Bolsa de empleo", "Convocatoria de empleo.", "31-Diciembre-2025 12:00", "Empleo")
        page1 = "<html>" + first + '<a href="?municipio=villanuevadelduque&amp;pag=2">2</a></html>'
        page2 = "<html>" + second + "</html>"
        one = parse_bando_page(page1, "https://www.bandomovil.com/web_widget.php?municipio=villanuevadelduque&pag=1")
        two = parse_bando_page(page2, "https://www.bandomovil.com/web_widget.php?municipio=villanuevadelduque&pag=2")
        self.assertTrue(_has_pagination(BeautifulSoup(page1, "html.parser"), 1))
        self.assertFalse(_has_pagination(BeautifulSoup(page2, "html.parser"), 2))
        self.assertEqual([row["id"] for row in one + two], [
            "villanueva-del-duque-bandomovil-101", "villanueva-del-duque-bandomovil-100"
        ])
        self.assertEqual(two[0]["fecha_publicacion"], "2025-12-31")

    def test_parses_paginated_official_bandos_category(self):
        first = '<article><h2><a href="https://www.villanuevadelduque.com/bando-uno/">Bando uno</a></h2><time datetime="2024-01-02T10:00:00+00:00"></time><div class="entry-summary">Resumen uno</div></article>'
        second = '<article><h2><a href="https://www.villanuevadelduque.com/bando-dos/">Bando dos</a></h2><time datetime="2023-12-31T10:00:00+00:00"></time><div class="entry-summary">Resumen dos</div></article>'
        page1 = first + '<a class="next" href="https://www.villanuevadelduque.com/category/bandos/page/2/">Siguiente</a>'
        page2 = second
        one = parse_wordpress_bandos_page(page1, "https://www.villanuevadelduque.com/category/bandos/")
        two = parse_wordpress_bandos_page(page2, "https://www.villanuevadelduque.com/category/bandos/page/2/")
        self.assertEqual(len(one + two), 2)
        self.assertEqual(one[0]["fecha_publicacion"], "2024-01-02")
        self.assertEqual(two[0]["categoria"], "Bandos")


if __name__ == "__main__":
    unittest.main()
