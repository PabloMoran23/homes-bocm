import unittest

from municipio.adapters.cabanillas import collect_municipal_archive, parse_notice_page


class CabanillasNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_date(self):
        page = '''<article id="post-123" class="post post-123 category-tablon-anuncios">
          <h2 class="entry-title"><a href="https://www.cabanillas.es/ayuda/">Concesión de ayuda</a></h2>
          <div class="post-date">16 Feb 2026</div><div class="entry-content">Ayuda para alumbrado</div>
        </article>'''
        rows = parse_notice_page(page, "https://www.cabanillas.es/tablon-de-anuncios/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "cabanillas-web-123")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-16")
        self.assertEqual(rows[0]["categoria"], "tablon anuncios")
        self.assertEqual(rows[0]["titulo"], "Concesión de ayuda")

    def test_discovers_and_reads_multiple_archive_pages(self):
        pages = {
            "https://www.cabanillas.es/tablon-de-anuncios/": '''<article id="post-1" class="post post-1"><h2><a href="https://www.cabanillas.es/uno/">Uno</a></h2></article><div class="pagination"><a href="https://www.cabanillas.es/tablon-de-anuncios/page/2/">2</a><a href="https://www.cabanillas.es/tablon-de-anuncios/page/3/">3</a></div>''',
            "https://www.cabanillas.es/tablon-de-anuncios/page/2/": '''<article id="post-2" class="post post-2"><h2><a href="https://www.cabanillas.es/dos/">Dos</a></h2></article><div class="pagination"><a href="https://www.cabanillas.es/tablon-de-anuncios/">1</a></div>''',
            "https://www.cabanillas.es/tablon-de-anuncios/page/3/": '''<article id="post-3" class="post post-3"><h2><a href="https://www.cabanillas.es/tres/">Tres</a></h2></article>''',
            "https://www.cabanillas.es/uno/": "<div class='entry-content'>Detalle uno</div>",
            "https://www.cabanillas.es/dos/": "<div class='entry-content'>Detalle dos</div>",
            "https://www.cabanillas.es/tres/": "<div class='entry-content'>Detalle tres</div>",
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        result = collect_municipal_archive(fetch=fetch, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual({row["id"] for row in result.anuncios}, {"cabanillas-web-1", "cabanillas-web-2", "cabanillas-web-3"})
        self.assertIn("https://www.cabanillas.es/tablon-de-anuncios/page/2/", visited)
        self.assertIn("https://www.cabanillas.es/tablon-de-anuncios/page/3/", visited)
        self.assertEqual(result.clicks, 2)


if __name__ == "__main__":
    unittest.main()
