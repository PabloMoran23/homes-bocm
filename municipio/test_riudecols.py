import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.riudecols import BOARD, RiudecolsAyuntamientoAdapter, parse_page


class RiudecolsAdapterTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        rows = parse_page({"edictes": [{
            "id_edicte": "123", "titol": "Borsa de treball d'auxiliar administratiu",
            "descripcio": "Bases de la convocatòria", "data_publicacio": "03/11/2026",
            "data_retirada": "20/11/2026", "tags": ["HISTORIC"],
            "classificacions": [{"concepte": "Matèries", "categoria": "Personal", "subcategoria": "Selecció"}],
        }]}, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "aoc-riudecols-123")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-03")
        self.assertEqual(rows[0]["fecha_fin"], "2026-11-20")
        self.assertIn("Personal", rows[0]["categoria"])
        self.assertEqual(rows[0]["estado_origen"], "HISTORIC")

    def test_reader_visits_all_pages_and_deduplicates(self):
        pages = {
            0: {"currentPage": 0, "totalPages": 2, "totalEdictes": 2, "edictes": [
                {"id_edicte": "1", "titol": "Acord de ple", "tags": ["ACTIU"]}]},
            1: {"currentPage": 1, "totalPages": 2, "totalEdictes": 2, "edictes": [
                {"id_edicte": "2", "titol": "Borsa de treball", "tags": ["HISTORIC"]}]},
        }
        visited = []

        def fake_fetch(url):
            page = int(parse_qs(urlparse(url).query)["page"][0])
            visited.append(page)
            return json.dumps(pages[page]).encode()

        adapter = RiudecolsAyuntamientoAdapter(config={"fetch": fake_fetch, "enrich_records": False})
        result = adapter.read_anuncios(BOARD)
        self.assertEqual(visited, [0, 1])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["id"] for x in result.anuncios], ["aoc-riudecols-1", "aoc-riudecols-2"])


if __name__ == "__main__":
    unittest.main()
