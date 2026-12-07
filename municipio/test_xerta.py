import unittest

from municipio.adapters.xerta import BOARD_URL, read_etauler


def rss(start, total, titles):
    items = "".join(
        f"<item><title>{title}</title><link>https://tauler.seu-e.cat/detall?idEns=4305210007&amp;idEdicte={idx}</link>"
        f"<description>{title}</description><guid>https://tauler.seu-e.cat/detall?idEns=4305210007&amp;idEdicte={idx}</guid>"
        f"<date>2026-03-0{idx}T00:00:00Z</date></item>"
        for idx, title in titles
    )
    return (
        '<?xml version="1.0"?><rss xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/" version="2.0"><channel>'
        f"<opensearch:totalResults>{total}</opensearch:totalResults>"
        "<opensearch:itemsPerPage>2</opensearch:itemsPerPage>"
        f"<opensearch:startIndex>{start}</opensearch:startIndex>{items}</channel></rss>"
    )


class XertaNoticeReaderTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_published_date(self):
        payload = rss(1, 1, [(1, "Convocatòria de personal de brigada municipal")])
        result = read_etauler(BOARD_URL, fetch=lambda url: payload)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatòria de personal de brigada municipal")
        self.assertEqual(notice["fecha_publicacion"], "2026-03-01")
        self.assertTrue(notice["id"].startswith("xerta-etauler-"))
        self.assertEqual(notice["documento_id"], "1")

    def test_reads_multiple_rss_pages_and_deduplicates(self):
        pages = {
            1: rss(1, 3, [(1, "Aprovació inicial del POUM"), (2, "Convocatòria de personal")]),
            3: rss(3, 3, [(2, "Convocatòria de personal"), (3, "Bando de tall de carrer")]),
        }
        visited = []

        def fetch(url):
            from urllib.parse import parse_qs, urlparse

            start = int(parse_qs(urlparse(url).query).get("startIndex", ["1"])[0])
            visited.append(start)
            if start == 1:
                return pages[1]
            return pages[3]

        result = read_etauler(BOARD_URL, fetch=fetch)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(visited, [1, 3])
        self.assertEqual([row["documento_id"] for row in result.anuncios], ["1", "2", "3"])


if __name__ == "__main__":
    unittest.main()
