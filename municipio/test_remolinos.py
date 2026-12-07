import unittest

from municipio.adapters.remolinos import (
    crawl_municipal_archive,
    parse_municipal_archive_page,
)


class RemolinosNoticeParserTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_with_published_date(self):
        page = '''<html><body><div class="notice">
          <span>3 junio, 2026</span>
          <h3><a href="https://remolinos.net/programa-de-fiestas-remolinos-2026/">Programa de Fiestas Remolinos 2026</a></h3>
          <p>Descarga el Programa en PDF</p>
        </div></body></html>'''
        rows, next_page = parse_municipal_archive_page(page, "https://remolinos.net/ayuntamiento/tablon-municipal/")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Programa de Fiestas Remolinos 2026")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-06-03")
        self.assertEqual(rows[0]["url"], "https://remolinos.net/programa-de-fiestas-remolinos-2026/")

    def test_crawls_multiple_archive_pages_and_deduplicates(self):
        first = '''<h3><a href="https://remolinos.net/aviso-a/">Aviso A</a></h3>
        <a class="page-numbers" href="https://remolinos.net/ayuntamiento/tablon-municipal/page/2/">Siguiente »</a>'''
        second = '''<h3><a href="https://remolinos.net/aviso-b/">Aviso B</a></h3>'''
        pages = {
            "https://remolinos.net/ayuntamiento/tablon-municipal/": first,
            "https://remolinos.net/ayuntamiento/tablon-municipal/page/2/": second,
        }
        rows, visited, truncated = crawl_municipal_archive(pages.__getitem__)
        self.assertEqual([row["titulo"] for row in rows], ["Aviso A", "Aviso B"])
        self.assertEqual(len(visited), 2)
        self.assertFalse(truncated)

    def test_repeated_archive_page_is_reported_as_truncated(self):
        first_url = "https://remolinos.net/ayuntamiento/tablon-municipal/"
        second_url = first_url + "page/2/"
        repeated = f'''<h3><a href="https://remolinos.net/aviso-a/">Aviso A</a></h3>
        <a class="page-numbers" href="{second_url}">Siguiente »</a>'''
        rows, visited, truncated = crawl_municipal_archive(lambda url: repeated)
        self.assertEqual(len(rows), 1)
        self.assertEqual(visited, [first_url, second_url])
        self.assertTrue(truncated)


if __name__ == "__main__":
    unittest.main()
