import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.santa_eugenia_de_berga import (
    BOARD_URL,
    ENS_ID,
    parse_notice,
    read_board,
)


class SantaEugeniaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_classification_and_dates(self):
        record = parse_notice({
            "id_edicte": "12345",
            "titol": "Subvencions per a activitats esportives",
            "descripcio": "Convocatòria municipal",
            "data_publicacio": "08/03/2024",
            "data_retirada": "28/03/2024",
            "tags": ["ACTIU"],
            "classificacions": [{
                "concepte": "Matèries",
                "categoria": "Subvencions i ajuts. Beques, premis i cursos",
                "subcategoria": None,
                "tipus": 2,
            }],
        })
        self.assertEqual(record["id"], f"aoc-etauler-{ENS_ID}-12345")
        self.assertEqual(record["fecha_publicacion"], "2024-03-08")
        self.assertEqual(record["fecha_fin"], "2024-03-28")
        self.assertEqual(record["categoria"][0]["categoria"], "Subvencions i ajuts. Beques, premis i cursos")
        self.assertIn("idEdicte=12345", record["url"])

    def test_reads_all_pages_and_deduplicates_records(self):
        visited = []

        def fake_fetch(url):
            query = parse_qs(urlparse(url).query)
            page = int(query["page"][0])
            visited.append(page)
            row = {
                "id_edicte": str(page + 1),
                "titol": "Anunci general",
                "descripcio": "Avís no urbanístic",
                "data_publicacio": "2024-01-02",
                "data_retirada": "2024-01-12",
                "tags": ["HISTORIC"],
                "classificacions": [{"categoria": "Població"}],
            }
            rows = [row] if page == 0 else [row, dict(row)]
            return json.dumps({"totalPages": 2, "edictes": rows}).encode()

        result = read_board(BOARD_URL, fetch=fake_fetch, page_size=2)
        self.assertEqual(visited, [0, 1])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "Anunci general")

    def test_later_page_failure_marks_partial_result_truncated(self):
        def fake_fetch(url):
            page = int(parse_qs(urlparse(url).query)["page"][0])
            if page:
                raise OSError("temporary failure")
            return json.dumps({
                "totalPages": 2,
                "edictes": [{"id_edicte": "1", "titol": "Anunci", "classificacions": []}],
            }).encode()

        result = read_board(BOARD_URL, fetch=fake_fetch, page_size=1)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
