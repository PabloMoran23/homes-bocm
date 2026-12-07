import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.almoharin import parse_list_page, read_municipal_boards


def card(doc_id, title, published):
    return f'''<div class="card card-horizontal"><span class="card-cell-content">
      <span class="card-metadata"><span class="date">{published}</span></span>
      <a class="card-title" href="/-/asset_publisher/x/content/id/{doc_id}">{title}</a>
    </span></div>'''


class AlmoharinParserTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_explicit_date(self):
        html = "<html><body>" + card(
            "42", "Aviso de cierre de instalaciones deportivas", "viernes, 17 marzo 2023"
        ) + "</body></html>"
        rows = parse_list_page(html, "https://www.almoharin.es/tablon-de-anuncios/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aviso de cierre de instalaciones deportivas")
        self.assertEqual(rows[0]["fecha_publicacion"], "2023-03-17")
        self.assertEqual(rows[0]["url"], "https://www.almoharin.es/-/asset_publisher/x/content/id/42")

    def test_archive_pagination_is_followed_and_deduplicated(self):
        pages = {
            1: card("1", "Bando de fiestas", "lunes, 1 enero 2024"),
            2: card("2", "Aprobación de presupuesto", "martes, 2 enero 2024")
               + card("1", "Bando de fiestas", "lunes, 1 enero 2024"),
            3: "<html><body><p>Fin del archivo</p></body></html>",
        }
        visited = []

        def fetch(url):
            query = parse_qs(urlparse(url).query)
            page_num = int(query.get("_com_liferay_asset_publisher_web_portlet_AssetPublisherPortlet_INSTANCE_mhQHI2oc3CU1_cur", ["1"])[0])
            visited.append(page_num)
            return pages[page_num]

        result = read_municipal_boards(
            "https://www.almoharin.es/tablon-de-anuncios/",
            fetch=fetch,
            delay_s=0,
            detail_pages=False,
        )
        self.assertEqual(visited, [1, 2, 3])
        self.assertEqual({row["id"] for row in result.anuncios}, {"almoharin-web-1", "almoharin-web-2"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
