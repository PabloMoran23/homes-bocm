import unittest
from unittest.mock import Mock

from municipio.adapters.mollerussa import BOARD_URL, parse_page, read_board


class MollerussaAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        payload = {"edictes": [{
            "id_edicte": "123", "titol": "Convocatòria de plaça d'administratiu",
            "descripcio": "Bases del procés selectiu", "data_publicacio": "2026-03-01",
            "data_retirada": "2026-03-15", "tags": ["ACTIU"],
            "classificacions": [{"concepte": "Personal", "categoria": "Ocupació pública", "subcategoria": None}],
        }]}
        [row] = parse_page(payload)
        self.assertIn("Convocatòria", row["titulo"])
        self.assertEqual("2026-03-01", row["fecha_publicacion"])
        self.assertEqual("2026-03-15", row["fecha_fin"])
        self.assertIn("Ocupació pública", row["categoria"])
        self.assertTrue(row["url"].startswith("https://"))

    def test_reads_each_api_page_and_unions_rows(self):
        pages = {
            0: {"totalPages": 2, "edictes": [{"id_edicte": "1", "titol": "Bando", "data_publicacio": "2026-01-02"}]},
            1: {"totalPages": 2, "edictes": [{"id_edicte": "2", "titol": "Licitació", "data_publicacio": "2026-01-03"}]},
        }
        calls = []
        def fetch(url, params, **kwargs):
            calls.append(params["page"])
            response = Mock(); response.json.return_value = pages[params["page"]]; response.raise_for_status.return_value = None
            return response
        result = read_board(BOARD_URL, fetch=fetch)
        self.assertEqual([0, 1], calls)
        self.assertEqual(2, len(result.anuncios))
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
