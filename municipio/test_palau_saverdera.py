import unittest

from municipio.adapters.palau_saverdera import PalauSaverderaAdapter


class PalauSaverderaTests(unittest.TestCase):
    def test_non_urban_notice_and_original_category_are_kept(self):
        row = PalauSaverderaAdapter.parse_page({"edictes": [{
            "id_edicte": "1712080001_1", "titol": "Subvencions llibres escolars",
            "descripcio": "Convocatòria municipal", "data_publicacio": "2026-03-02",
            "data_retirada": "2026-04-02", "classificacions": [
                {"categoria": "Subvencions", "subcategoria": "Ajuts"}],
        }]})[0]
        self.assertIn("Subvencions", row["titulo"])
        self.assertEqual("2026-03-02", row["fecha_publicacion"])
        self.assertEqual("Subvencions", row["categoria"])
        self.assertTrue(row["id"].startswith("aoc-etau-"))

    def test_pagination_result_union(self):
        first = PalauSaverderaAdapter.parse_page({"edictes": [{"id_edicte": "1", "titol": "Urbanisme"}]})
        second = PalauSaverderaAdapter.parse_page({"edictes": [{"id_edicte": "2", "titol": "Borsa de treball"}]})
        union = {row["documento_id"]: row for row in first + second}
        self.assertEqual({"1", "2"}, set(union))
        self.assertIn("Borsa de treball", union["2"]["titulo"])


if __name__ == "__main__":
    unittest.main()
