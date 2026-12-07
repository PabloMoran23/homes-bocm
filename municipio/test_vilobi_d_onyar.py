import unittest

from municipio.adapters.vilobi_d_onyar import DEFAULT_BOARD, ENS, VilobiDOnyarAdapter


class VilobiDOnyarTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_documented_dates(self):
        payload = {"totalEdictes": 1, "edictes": [{
            "id_edicte": "abc-123", "titol": "Convocatòria de personal",
            "descripcio": "Borsa de treball", "data_publicacio": "2026-03-04",
            "data_retirada": "2026-03-20", "classificacions": [
                {"concepte": "Matèries", "categoria": "Recursos Humans"}],
        }]}
        rows, total = VilobiDOnyarAdapter.parse_page(payload, DEFAULT_BOARD)
        self.assertEqual(total, 1)
        self.assertEqual(rows[0]["id"], "etauler-vilobi-d-onyar-abc-123")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertIn("Recursos Humans", rows[0]["categoria"])
        self.assertIn("https://", rows[0]["url"])

    def test_reads_all_pages_and_deduplicates(self):
        calls = []
        def fetch(url):
            calls.append(url)
            page = int(url.split("page=")[1].split("&")[0])
            data = {
                1: [{"id_edicte": "one", "titol": "Anunci 1"}, {"id_edicte": "two", "titol": "Anunci 2"}],
                2: [{"id_edicte": "two", "titol": "Anunci 2"}, {"id_edicte": "three", "titol": "Anunci 3"}],
            }[page]
            return {"totalEdictes": 3, "edictes": data}
        adapter = VilobiDOnyarAdapter("vilobi-d-onyar", {"fetch_json": fetch})
        result = adapter.read_anuncios(DEFAULT_BOARD)
        self.assertEqual(len(calls), 2)
        self.assertEqual([x["documento_id"] for x in result.anuncios], ["one", "two", "three"])
        self.assertFalse(result.truncated)
        self.assertEqual(ENS, "1723330008")


if __name__ == "__main__":
    unittest.main()
