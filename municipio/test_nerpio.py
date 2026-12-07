from __future__ import annotations

import unittest

from municipio.adapters.nerpio import parse_joomla_page, parse_sede_list


class NerpioAdapterParserTests(unittest.TestCase):
    def test_sede_captures_non_urbanism_notice_and_explicit_dates(self):
        html = """
        <h2>Anuncios publicados</h2><table><tr><th>Fecha</th><th>Anuncio</th></tr>
        <tr><td><a href="anuncio.aspx?id=72120">ver</a></td>
        <td>13/08/2026 - 30/06/2027</td><td>PROGRAMA APOYO ACTIVO AL EMPLEO</td></tr></table>
        """
        rows = parse_sede_list(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "PROGRAMA APOYO ACTIVO AL EMPLEO")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-08-13")
        self.assertEqual(rows[0]["fecha_fin"], "2027-06-30")
        self.assertEqual(rows[0]["id"], "nerpio-sedipualba-72120")

    def test_archive_pagination_and_all_notices_are_parsed(self):
        first = """
        <div class="item" itemprop="blogPost">
          <h2 itemprop="headline">Programa de apoyo al empleo</h2>
          <div class="item-intro"><p>Convocatoria pública.</p></div>
          <div id="attachmentsList_com_content_article_456"></div>
        </div>
        <a href="/tablon-de-anuncios?start=12">2</a>
        """
        second = """
        <div class="item" itemprop="blogPost">
          <h2 itemprop="headline">Bando de fiestas</h2>
          <div class="item-intro"><p>Se informa a los vecinos.</p></div>
          <div id="attachmentsList_com_content_article_457"></div>
        </div>
        """
        first_rows, next_pages = parse_joomla_page(first, "https://www.ayuntamientonerpio.es/tablon-de-anuncios")
        second_rows, final_pages = parse_joomla_page(second, next_pages[0])
        self.assertEqual(next_pages, ["https://www.ayuntamientonerpio.es/tablon-de-anuncios?start=12"])
        self.assertEqual(len(first_rows), 1)
        self.assertEqual(len(second_rows), 1)
        self.assertEqual(first_rows[0]["titulo"], "Programa de apoyo al empleo")
        self.assertEqual(first_rows[0]["id"], "nerpio-web-article-456")
        self.assertEqual(second_rows[0]["titulo"], "Bando de fiestas")
        self.assertEqual(final_pages, [])


if __name__ == "__main__":
    unittest.main()
