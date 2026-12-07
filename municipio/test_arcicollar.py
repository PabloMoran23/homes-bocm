import unittest
from unittest.mock import Mock

from municipio.adapters.arcicollar import parse_wordpress_page, read_wordpress_archive


class ArcicollarArchiveTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '''<article class="et_pb_post"><h2 class="entry-title"><a href="https://www.aytoarcicollar.es/tablon-de-anuncios/fiestas/">Fiestas patronales</a></h2><p class="post-meta"><span class="published">Jun 3, 2024</span></p><div class="post-content-inner"><p>Programa municipal de fiestas.</p></div></article>'''
        rows, _ = parse_wordpress_page(page, "https://www.aytoarcicollar.es/tablon-de-anuncios/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Fiestas patronales")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-06-03")
        self.assertEqual(rows[0]["categoria"], "Tablón de anuncios")

    def test_walks_pagination_and_deduplicates(self):
        root = "https://www.aytoarcicollar.es/category/tablon-de-anuncios/"
        page2 = root + "page/2/"
        docs = {
            root: '''<article class="et_pb_post"><h2 class="entry-title"><a href="https://www.aytoarcicollar.es/tablon-de-anuncios/a/">A</a></h2></article><div class="pagination"><a href="''' + page2 + '''">2</a></div>''',
            page2: '''<article class="et_pb_post"><h2 class="entry-title"><a href="https://www.aytoarcicollar.es/tablon-de-anuncios/b/">B</a></h2></article>''',
        }
        calls = []
        def get(url, **kwargs):
            calls.append(url)
            response = Mock(status_code=200, url=url, text=docs[url])
            response.raise_for_status.return_value = None
            return response
        result = read_wordpress_archive(root, get=get)
        self.assertEqual(calls, [root, page2])
        self.assertEqual([r["titulo"] for r in result.anuncios], ["A", "B"])
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)


if __name__ == "__main__":
    unittest.main()
