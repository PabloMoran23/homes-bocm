import unittest

from municipio.adapters.masdenverge import crawl_news, parse_tauler_page, parse_tauler_rss


class MasdenvergeAdapterTests(unittest.TestCase):
    def test_tauler_keeps_non_urbanism_notice_and_original_category(self):
        rows = parse_tauler_page({"edictes": [{
            "id_edicte": "123", "titol": "Convocatòria d'ocupació pública",
            "descripcio": "Plaça de personal laboral", "data_publicacio": "2026-03-04",
            "data_retirada": "14/03/2026", "tags": ["ACTIU"],
            "classificacions": [
                {"concepte": "Tipus de documents", "categoria": "Convocatòria", "subcategoria": None},
                {"concepte": "Procedència", "categoria": "Interna", "subcategoria": "Personal"},
            ],
        }]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Convocatòria")
        self.assertEqual(rows[0]["procedimiento"], "Personal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertEqual(rows[0]["fecha_fin"], "2026-03-14")

    def test_tauler_rss_captures_current_board_notice(self):
        xml = '''<rss><channel><item><title>PLE ORDINARI</title>
          <link>https://tauler.seu-e.cat/detall?idEns=4307860009&amp;idEdicte=456</link>
          <description>Convocatòria pública</description><pubDate>Sun, 29 Nov 2026 23:00:00 GMT</pubDate>
        </item></channel></rss>'''
        rows = parse_tauler_rss(xml)
        self.assertEqual(rows[0]["id"], "masdenverge-etauler-456")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-29")

    def test_news_crawler_visits_all_pages_and_keeps_non_notice_content(self):
        base = "https://www.masdenverge.cat/noticies"
        pages = {
            base: '''<div class="views-row"><div class="node-news">
              <div class="field-name-title"><h2><a href="/noticies/anunci-ajut">Anunci d'ajut</a></h2></div>
              <div class="field-name-info-news"><b>02/01/2026</b></div></div></div>
              <ul class="pager"><li class="pager-next"><a href="/noticies?page=1">Next</a></li></ul>''',
            base + "?page=1": '''<div class="views-row"><div class="node-news">
              <div class="field-name-title"><h2><a href="/noticies/festes">Festa major</a></h2></div>
            </div></div>''',
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        rows, count, truncated = crawl_news(fetch, base)
        self.assertFalse(truncated)
        self.assertEqual(count, 2)
        self.assertEqual(len(visited), 2)
        self.assertEqual({row["titulo"] for row in rows}, {"Anunci d'ajut", "Festa major"})
        self.assertEqual(next(row for row in rows if row["titulo"] == "Anunci d'ajut")["fecha_publicacion"], "2026-01-02")


if __name__ == "__main__":
    unittest.main()
