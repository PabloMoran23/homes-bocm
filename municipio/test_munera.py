import unittest

from municipio.adapters.munera import parse_page


def item(i, title, dates):
    return f'''<tr class="clickable"><td><a href="https://munera.sedipualba.es/tablondeanuncios/anuncio.aspx?id={i}"><img alt="{title}" /></a></td><td><span id="x_lblFecha">{dates}</span></td><td>{title}</td></tr>'''


class MuneraBoardParserTests(unittest.TestCase):
    def test_includes_non_urbanism_notices_and_explicit_dates(self):
        markup = item(11, "Bases bolsa de empleo de auxiliar", "02/04/2026 - 20/04/2026")
        rows, _, _ = parse_page(markup)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bases bolsa de empleo de auxiliar")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-04-02")
        self.assertEqual(rows[0]["fecha_fin"], "2026-04-20")
        self.assertEqual(rows[0]["id"], "munera-sedipualba-11")

    def test_collects_rows_from_multiple_pages_for_union(self):
        page1 = item(1, "Bando de fiestas", "01/01/2026 - 31/01/2026")
        page2 = item(2, "Aprobación inicial ordenanza", "02/01/2026 - 01/02/2026")
        first, _, values = parse_page('<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"><option value="0">1</option><option value="1">2</option></select>' + page1)
        second, _, _ = parse_page(page2)
        by_id = {r["id"]: r for r in first + second}
        self.assertEqual(values, ["0", "1"])
        self.assertEqual(set(by_id), {"munera-sedipualba-1", "munera-sedipualba-2"})


if __name__ == "__main__":
    unittest.main()
