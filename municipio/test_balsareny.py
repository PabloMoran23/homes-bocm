import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.balsareny import BOARD_URL, read_etauler


def listing(notice_id, title, date, state="ACTIU"):
    return {
        "id_edicte": str(notice_id),
        "titol": title,
        "descripcio": title,
        "data_publicacio": date,
        "data_retirada": "2026-12-31",
        "tags": [state],
    }


class BalsarenyAdapterTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self):
        pages = {
            0: {
                "totalEdictes": 2,
                "totalPages": 2,
                "currentPage": 0,
                "edictes": [listing("101", "Oferta d'ocupació pública", "2026-11-01")],
            },
            1: {
                "totalEdictes": 2,
                "totalPages": 2,
                "currentPage": 1,
                "edictes": [listing("102", "Aprovació inicial del POUM", "2026-10-12", "HISTORIC")],
            },
        }
        visited = []

        def fetch(url):
            parsed = urlparse(url)
            if parsed.path.endswith("/edictes"):
                page = int(parse_qs(parsed.query)["page"][0])
                visited.append(page)
                return pages[page]
            return {"documents": [], "adjunts": [], "classificacions": []}

        result = read_etauler(BOARD_URL, fetch_json=fetch, page_size=1)

        self.assertEqual(visited, [0, 1])
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual([row["documento_id"] for row in result.anuncios], ["101", "102"])
        self.assertEqual(result.anuncios[0]["titulo"], "Oferta d'ocupació pública")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-01")
        self.assertEqual(result.anuncios[1]["estado"], "HISTORIC")

    def test_keeps_first_page_and_marks_failed_later_page_truncated(self):
        def fetch(url):
            parsed = urlparse(url)
            if parsed.path.endswith("/edictes"):
                page = int(parse_qs(parsed.query)["page"][0])
                if page == 1:
                    raise OSError("temporary API failure")
                return {
                    "totalEdictes": 2,
                    "totalPages": 2,
                    "currentPage": 0,
                    "edictes": [listing("201", "Bando municipal", "2026-10-01")],
                }
            return {"documents": [], "adjunts": [], "classificacions": []}

        result = read_etauler(BOARD_URL, fetch_json=fetch, page_size=1)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
