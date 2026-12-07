import unittest

from municipio.adapters.ultzama import parse_page, read_ultzama


def page(n, kind, title, url):
    last = 2 if n == 1 else 2
    return f'''<div class="documents-block"><table><tbody><tr><td><a href="{url}">{title}</a>
      <span class="label">tablón de anuncios</span><span class="label">Pleno</span></td><td><small>02/03/2026</small></td></tr></tbody></table></div>
      <div class="pagination"><li class="active"><span>{n}</span></li><li><a href="/es/transparencia?posts-page=2">2</a></li></div>
      <div class="pagination"><li class="active"><span>{n}</span></li><li><a href="/es/transparencia?documents-page=2">2</a></li></div>'''


class UltzamaTests(unittest.TestCase):
    def test_non_urban_notice_and_original_metadata(self):
        html = page(1, "posts-page", "Convocatoria de pleno", "/es/seccion/noticias/pleno")
        rows, totals = parse_page(html, "https://ultzama.eus/es/transparencia")
        self.assertEqual("Convocatoria de pleno", rows[0]["titulo"])
        self.assertEqual("2026-03-02", rows[0]["fecha_publicacion"])
        self.assertEqual("Pleno", rows[0]["categoria"])
        self.assertEqual(2, totals["posts-page"])

    def test_reads_all_pages_from_both_archives(self):
        calls = []
        def fake(url):
            calls.append(url)
            if "posts-page=2" in url:
                return page(2, "posts-page", "Empleo", "/es/seccion/noticias/empleo")
            if "documents-page=2" in url:
                return page(2, "documents-page", "Ordenanza", "/es/seccion/noticias/ordenanza")
            return page(1, "posts-page", "Convocatoria de pleno", "/es/seccion/noticias/pleno")
        result = read_ultzama("https://ultzama.eus/es/transparencia", fetch=fake)
        self.assertFalse(result.truncated)
        self.assertEqual(3, len(result.anuncios))
        self.assertEqual(3, len(calls))
        self.assertTrue(any("documents-page=2" in x for x in calls))


if __name__ == "__main__":
    unittest.main()
