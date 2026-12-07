import unittest

from municipio.adapters.avinyonet_del_penedes import (
    API_ROOT,
    BOARD_URL,
    ENS_ID,
    _api_url,
    parse_notice_pages,
    read_anuncios,
)


class AvinyonetTaulerTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_original_classification(self):
        rows = parse_notice_pages([{
            "totalPages": 1,
            "edictes": [{
                "id_edicte": "9001", "titol": "Convocatòria de personal laboral",
                "descripcio": "Bases per a una plaça de conserge", "tags": ["ACTIU"],
                "data_publicacio": "2026-03-02", "data_retirada": "2026-03-20",
                "classificacions": [{"concepte": "Matèries", "categoria": "Ocupació pública", "subcategoria": None}],
            }],
        }])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "aoc-etauler-avinyonet-9001")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-02")
        self.assertEqual(rows[0]["fecha_fin"], "2026-03-20")
        self.assertEqual(rows[0]["categoria"], ["Matèries/Ocupació pública"])
        self.assertIn("9001", rows[0]["url"])

    def test_reader_visits_multiple_pages_and_details(self):
        page_data = {
            0: {"totalEdictes": 2, "totalPages": 2, "currentPage": 0,
                "edictes": [{"id_edicte": "11", "titol": "Contractació menor", "tags": ["ACTIU"], "data_publicacio": "2026-01-03"}]},
            1: {"totalEdictes": 2, "totalPages": 2, "currentPage": 1,
                "edictes": [{"id_edicte": "12", "titol": "Borsa de treball", "tags": ["HISTORIC"], "data_publicacio": "2025-11-12"}]},
        }
        details = {
            "11": {"id_edicte": "11", "titol": "Contractació menor", "documents": [], "adjunts": [], "classificacions": []},
            "12": {"id_edicte": "12", "titol": "Borsa de treball", "documents": [], "adjunts": [], "classificacions": []},
        }
        visited = []

        def fetch(url):
            visited.append(url)
            if "/api/edictes/" in url:
                return details[url.split("/api/edictes/")[1].split("?")[0]]
            page = int(url.split("page=")[1].split("&")[0])
            return page_data[page]

        result = read_anuncios(BOARD_URL, fetch=fetch)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertTrue(any("page=1" in u and "/api/edictes?" in u for u in visited))
        self.assertTrue(any("/api/edictes/12?" in u for u in visited))
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2025-11-12")

    def test_service_urls_are_official_and_entity_scoped(self):
        self.assertEqual(ENS_ID, "801370005")
        self.assertTrue(BOARD_URL.startswith("https://"))
        self.assertEqual(_api_url("edictes", ens=ENS_ID, locale="ca"),
                         f"{API_ROOT}/edictes?ens=801370005&locale=ca")


if __name__ == "__main__":
    unittest.main()
