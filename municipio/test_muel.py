import unittest

from municipio.adapters.muel import parse_bando_archive, read_bando_archive
from municipio.gestiona_board import read_board


class MuelNoticeParserTests(unittest.TestCase):
    def test_bando_archive_preserves_non_urbanism_notice_and_date(self):
        page = '''<html><div class="post-content"><h2 class="entry-title">
          <a href="https://muel.es/2026/03/04/corte-agua/">Corte de agua</a></h2>
          <time datetime="2026-03-04T10:00:00+01:00">4 marzo 2026</time>
          <div class="entry-summary"><p>Aviso de interrupción del suministro.</p></div>
          </div><div class="pagination"><a class="next page-numbers" href="/category/bando/page/2/">Next</a></div></html>'''
        rows, next_url = parse_bando_archive(page, "https://muel.es/category/bando/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Bando")
        self.assertEqual(rows[0]["titulo"], "Corte de agua")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertEqual(next_url, "https://muel.es/category/bando/page/2/")

    def test_bando_archive_visits_all_pages_and_deduplicates(self):
        pages = {
            "https://muel.es/category/bando/": '''<h2 class="entry-title"><a href="/2026/01/a/">A</a></h2>
              <a class="next page-numbers" href="/category/bando/page/2/">Next</a>''',
            "https://muel.es/category/bando/page/2/": '''<h2 class="entry-title"><a href="/2026/01/a/">A</a></h2>
              <h2 class="entry-title"><a href="/2026/01/b/">B</a></h2>''',
            "https://muel.es/2026/01/a/": "<article><div class='entry-content'>A body</div></article>",
            "https://muel.es/2026/01/b/": "<article><div class='entry-content'>B body</div></article>",
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        result = read_bando_archive(fetch=fetch)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited.count("https://muel.es/category/bando/page/2/"), 1)

    def test_gestiona_reader_paginates_all_notices(self):
        first_url = "https://muel.sedelectronica.es/board/"
        first = '''<table><tr><td class="class_name">Taller municipal</td>
          <td class="class_folderCode">EXP-1</td><td class="class_boardCategory">Empleo</td></tr></table>
          <a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Más</a>'''
        second = '''<table><tr><td class="class_name">Corte de agua</td>
          <td class="class_description">Aviso de servicio</td></tr></table>'''
        pages = {first_url: first, "https://muel.sedelectronica.es/next": second}
        result = read_board(first_url, delay_s=0, fetch=lambda request: pages[request.full_url], sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Taller municipal", "Corte de agua"})


if __name__ == "__main__":
    unittest.main()
