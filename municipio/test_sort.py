import unittest
from urllib.parse import urlparse, parse_qs

from municipio.adapters.sort import SortAyuntamientoAdapter


class SortBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_and_page_union(self):
        adapter = SortAyuntamientoAdapter("sort", {"page_size": 1})
        calls = []

        def fake_json(url, *, data=None):
            calls.append(url)
            path = urlparse(url).path
            query = parse_qs(urlparse(url).query)
            if path.endswith("/api/edictes"):
                page = int(query["page"][0])
                entries = [
                    {"id_edicte": "100", "titol": "Convocatòria de personal", "descripcio": "Plaça administrativa", "data_publicacio": "2026-04-01", "data_retirada": "2026-04-20", "tags": ["ACTIU"], "classificacions": [{"concepte": "Tipus", "categoria": "Publicació", "subcategoria": "Edicte"}]},
                    {"id_edicte": "101", "titol": "Padró fiscal", "descripcio": "Exposició pública del padró", "data_publicacio": "2026-03-01", "data_retirada": "2026-03-31", "tags": ["HISTORIC"], "classificacions": []},
                ]
                return {"totalEdictes": 2, "totalPages": 2, "edictes": [entries[page]]}
            self.fail(f"Unexpected API request: {url}")

        adapter._json = fake_json
        result = adapter.read_anuncios("https://tauler.seu-e.cat/inici?idEns=2520940003")
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual([a["documento_id"] for a in result.anuncios], ["100", "101"])
        self.assertEqual(result.anuncios[0]["categoria"], "Publicació")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-04-01")
        self.assertEqual(sum("/api/edictes?page=" in call for call in calls), 2)

    def test_missing_page_is_truncated(self):
        adapter = SortAyuntamientoAdapter("sort", {"page_size": 1})
        adapter._json = lambda url, **kwargs: {"totalPages": 2, "totalEdictes": 2, "edictes": []}
        result = adapter.read_anuncios("https://tauler.seu-e.cat/inici?idEns=2520940003")
        self.assertTrue(result.truncated)
        self.assertEqual(result.anuncios, [])


if __name__ == "__main__":
    unittest.main()
