import unittest

from municipio.adapters.valle_de_yerri import (
    BOARD, crawl_listing, parse_listing, parse_municipal_archive,
)


class ValleDeYerriBoardTests(unittest.TestCase):
    def test_listing_keeps_publication_window_and_stable_source_id(self):
        html = '''<table class="gridview"><tr><th>Fecha</th><th>Anuncio</th></tr>
        <tr><td>10/11/2026 - 21/12/2026</td><td><a href="anuncio.aspx?id=28373">Información pública cantera</a></td></tr>
        </table>'''
        rows, next_page = parse_listing(html)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "sedipualba-yerri-28373")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-10")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-21")
        self.assertEqual(rows[0]["url"], "https://sedeelectronica.yerri.es/tablondeanuncios/anuncio.aspx?id=28373")

    def test_follows_all_exposed_pages_and_deduplicates(self):
        pages = {
            BOARD: '''<table class="gridview"><tr><td>01/02/2026 - 03/02/2026</td><td><a href="anuncio.aspx?id=1">Bando</a></td></tr></table><a rel="next" href="?page=2">Siguiente</a>''',
            "https://sedeelectronica.yerri.es/tablondeanuncios/default.aspx?page=2": '''<table class="gridview"><tr><td>04/02/2026 - 05/02/2026</td><td><a href="anuncio.aspx?id=2">Empleo público</a></td></tr><tr><td>01/02/2026 - 03/02/2026</td><td><a href="anuncio.aspx?id=1">Bando</a></td></tr></table>''',
        }
        rows, page_count, truncated = crawl_listing(lambda url: pages[url])
        self.assertEqual(page_count, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["documento_id"] for row in rows], ["1", "2"])

    def test_failed_later_page_marks_partial_capture(self):
        first = '''<table class="gridview"><tr><td>01/02/2026</td><td><a href="anuncio.aspx?id=1">Bando</a></td></tr></table><a rel="next" href="?page=2">Siguiente</a>'''
        def fetch(url):
            if url == BOARD:
                return first
            raise OSError("temporary failure")
        rows, page_count, truncated = crawl_listing(fetch)
        self.assertEqual(len(rows), 1)
        self.assertEqual(page_count, 1)
        self.assertTrue(truncated)

    def test_municipal_archive_keeps_notice_posts_and_iso_date(self):
        html = '''<article><h2><a href="https://www.yerri.es/empleo-publico/">Plaza municipal</a></h2>
        <time datetime="2024-07-31T12:58:51+02:00">31 julio 2024</time></article>'''
        rows, next_page = parse_municipal_archive(html)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "yerri-tablon-empleo-publico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-07-31")


if __name__ == "__main__":
    unittest.main()
