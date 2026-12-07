import unittest

from municipio.adapters.sartaguda import read_municipal_archive


def page(title, slug, next_page=None):
    nxt = f'<a class="next page-numbers" href="{next_page}">Siguiente</a>' if next_page else ""
    return f'''<div class="vc_grid-item"><div class="vc_gitem-post-data-source-post_title">{title}</div>
      <a class="vc_gitem-link" href="https://sartaguda.net/{slug}/"></a>
      <div class="vc_gitem-post-data-source-post_excerpt">Descripción de {title}</div></div>{nxt}'''


class SartagudaArchiveTests(unittest.TestCase):
    def test_captures_non_urbanism_notice_without_category_filter(self):
        markup = page("Rolde IAE 2025", "rolde-iae-2025")
        result = read_municipal_archive(fetch=lambda _: markup)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Rolde IAE 2025")
        self.assertEqual(result.anuncios[0]["url"], "https://sartaguda.net/rolde-iae-2025/")
        self.assertFalse(result.truncated)

    def test_follows_all_archive_pages_and_deduplicates(self):
        pages = {
            "https://sartaguda.net/avisos-municipales/": page("Rolde IAE 2025", "rolde-iae-2025", "/avisos-municipales/page/2/"),
            "https://sartaguda.net/avisos-municipales/page/2/": page("Bando municipal", "bando-municipal"),
        }
        visited = []
        def fetch(url):
            visited.append(url)
            return pages[url]
        result = read_municipal_archive(fetch=fetch)
        self.assertEqual(visited, list(pages))
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Rolde IAE 2025", "Bando municipal"})
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
