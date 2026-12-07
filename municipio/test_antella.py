import unittest

from municipio.adapters.antella import AntellaAyuntamientoAdapter, parse_listing


def listing(title: str, notice_id: int, published: str, next_href: str = "") -> str:
    next_link = f'<a href="{next_href}">Siguiente</a>' if next_href else ""
    return f'''<html><table class="gridview"><tr><th>Fecha</th><th>Anuncio</th></tr>
      <tr><td>{published} - 31/12/2027</td><td><a href="/tablondeanuncios/anuncio.aspx?id={notice_id}" title="{title}"><img alt="{title}"></a></td></tr>
      </table>{next_link}</html>'''


class AntellaParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_explicit_dates(self):
        rows, next_page = parse_listing(
            listing("Anunci llista definitiva alumnat EIM Colorins", 42, "03/06/2026"),
            "https://antella.sede.dival.es/tablondeanuncios/default.aspx",
        )
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "antella-sedipualba-42")
        self.assertEqual(rows[0]["titulo"], "Anunci llista definitiva alumnat EIM Colorins")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-06-03")
        self.assertEqual(rows[0]["fecha_fin"], "2027-12-31")

    def test_listing_pagination_and_deduplication(self):
        first = listing("Subvenció de transport", 9, "09/07/2026", "?page=2")
        second = listing("Subvenció de transport", 9, "09/07/2026")
        first_rows, next_page = parse_listing(first, "https://antella.sede.dival.es/tablondeanuncios/default.aspx")
        second_rows, final_page = parse_listing(second, "https://antella.sede.dival.es/tablondeanuncios/default.aspx?page=2")
        self.assertEqual(next_page, "https://antella.sede.dival.es/tablondeanuncios/default.aspx?page=2")
        self.assertIsNone(final_page)
        union = {row["id"]: row for row in first_rows + second_rows}
        self.assertEqual(len(union), 1)
        self.assertEqual(union["antella-sedipualba-9"]["fecha_publicacion"], "2026-07-09")


if __name__ == "__main__":
    unittest.main()
