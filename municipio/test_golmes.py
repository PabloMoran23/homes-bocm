import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.golmes import BOARD_URL, ENS_ID, _iso, _read_board


class GolmesAdapterTests(unittest.TestCase):
    def test_explicit_dates_are_normalized(self):
        self.assertEqual(_iso("2026-03-05"), "2026-03-05")
        self.assertEqual(_iso("05/03/2026"), "2026-03-05")
        self.assertIsNone(_iso(""))
        self.assertIsNone(_iso("not a date"))

    def test_reads_all_categories_and_every_page_of_active_and_archive_lists(self):
        # Stable fixture that includes a non-urbanism notice and second-page rows.
        pages = {
            ("1", 0): {
                "totalPages": 2,
                "edictes": [{
                    "id_edicte": "101", "titol": "Contractació de personal",
                    "descripcio": "Convocatòria pública", "data_publicacio": "2026-03-05",
                    "data_retirada": None, "classificacions": [
                        {"concepte": "Matèries", "categoria": "Ocupació", "subcategoria": None}
                    ], "tags": ["ACTIU"],
                }],
            },
            ("1", 1): {
                "totalPages": 2,
                "edictes": [{
                    "id_edicte": "102", "titol": "Aprovació inicial d'una modificació del POUM",
                    "descripcio": "Informació pública", "data_publicacio": "2026-02-01",
                    "data_retirada": "2026-03-01", "classificacions": [], "tags": ["HISTORIC"],
                }],
            },
            ("2", 0): {
                "totalPages": 1,
                "edictes": [{
                    "id_edicte": "103", "titol": "Aprovació d'una subvenció esportiva",
                    "descripcio": "Bases reguladores", "data_publicacio": "2025-11-30",
                    "data_retirada": "2025-12-30", "classificacions": [], "tags": ["HISTORIC"],
                }],
            },
        }
        requests = []

        def fake_json(url, body=None):
            requests.append((url, body))
            parsed = urlparse(url)
            if "/edictes?" in url:
                query = parse_qs(parsed.query)
                state = body["state"]
                page = int(query["page"][0])
                self.assertEqual(query["ens"], [ENS_ID])
                self.assertEqual(body["conceptes"], [])
                self.assertEqual(body["cerca"], "")
                return pages[(state, page)]
            if "/api/edictes/" in url:
                return {"referencies": [], "documents": [], "adjunts": []}
            self.fail(f"Unexpected source request: {url}")

        result = _read_board(BOARD_URL, fetch_json=fake_json)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(
            [row["titulo"] for row in result.anuncios],
            ["Contractació de personal", "Aprovació inicial d'una modificació del POUM", "Aprovació d'una subvenció esportiva"],
        )
        self.assertEqual(result.anuncios[0]["categoria"][0]["categoria"], "Ocupació")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-03-05")
        self.assertEqual(result.anuncios[1]["fecha_fin"], "2026-03-01")
        self.assertTrue(all(row["id"].startswith(f"golmes-etauler-{ENS_ID}-") for row in result.anuncios))
        self.assertTrue(all(row["url"].startswith("https://") for row in result.anuncios))
        self.assertEqual(len(requests), 6)  # three listing pages plus three details


if __name__ == "__main__":
    unittest.main()
