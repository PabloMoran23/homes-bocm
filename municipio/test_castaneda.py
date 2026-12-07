from __future__ import annotations

import unittest

from municipio.adapters.castaneda import parse_archive_page, read_employment_archive


class CastanedaAdapterTests(unittest.TestCase):
    def test_non_urbanism_employment_notice_and_metadata(self):
        page = '''<div class="col1"><a class="text-dark" href="/convocatoria/">Convocatoria de empleo público</a>
                  <div class="mb-1 text-muted">marzo 1, 2024</div></div>'''
        rows, next_page = parse_archive_page(page, "https://aytocastaneda.com/category/empleo-publico/")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-03-01")
        self.assertEqual(rows[0]["categoria"], "Empleo público")
        self.assertTrue(rows[0]["id"].startswith("castaneda-web-empleo-"))

    def test_follows_all_archive_pages_and_returns_union(self):
        pages = {
            "https://aytocastaneda.com/category/empleo-publico/": '''
                <div class="col1">
                <a class="text-dark" href="/empleo/1">Primera convocatoria</a>
                <div class="mb-1 text-muted">marzo 1, 2024</div>
                </div>
                <a href="/category/empleo-publico/page/2/">Página siguiente &raquo;</a>''',
            "https://aytocastaneda.com/category/empleo-publico/page/2/": '''
                <div class="col1">
                <a class="text-dark" href="/empleo/2">Acta del tribunal</a>
                <div class="mb-1 text-muted">noviembre 6, 2023</div>
                </div>''',
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        rows, page_count, truncated = read_employment_archive(fetch=fetch, fetch_detail=lambda url: "")
        self.assertEqual(page_count, 2)
        self.assertEqual(len(rows), 2)
        self.assertFalse(truncated)
        self.assertEqual(visited, list(pages))
        self.assertEqual({row["fecha_publicacion"] for row in rows}, {"2024-03-01", "2023-11-06"})


if __name__ == "__main__":
    unittest.main()
