import unittest
from unittest.mock import patch

from municipio.adapters.vilajuiga import VilajuigaAyuntamientoAdapter, parse_edictes


class VilajuigaParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata(self):
        rows = parse_edictes({"edictes": [{
            "id_edicte": "1722350006_1", "titol": "Convocatòria de personal",
            "descripcio": "Borsa de treball (Exp. X2026000453)",
            "data_publicacio": "2026-11-16", "data_retirada": "2026-11-30",
            "classificacions": [
                {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal"},
                {"concepte": "Procedència", "categoria": "Interna", "subcategoria": "Àrea de Presidència"},
            ], "tags": ["HISTORIC"]
        }]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Recursos Humans / Dotació de personal")
        self.assertEqual(rows[0]["procedimiento"], "Interna / Àrea de Presidència")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-16")
        self.assertEqual(rows[0]["expediente"], "X2026000453")

    def test_pagination_contract_and_empty_page_are_detected(self):
        first = {"totalEdictes": 2, "totalPages": 2, "edictes": [{"id_edicte": "e1", "titol": "Uno"}]}
        second = {"totalEdictes": 2, "totalPages": 2, "edictes": [{"id_edicte": "e2", "titol": "Dos"}]}
        self.assertEqual(VilajuigaAyuntamientoAdapter.parse_page(first)[1:], (2, 2))
        with patch("municipio.adapters.vilajuiga._fetch", side_effect=[
            __import__("json").dumps(first).encode(), __import__("json").dumps(second).encode(),
            b'{"documents":[]}', b'{"documents":[]}'
        ]) as fetch:
            result = VilajuigaAyuntamientoAdapter("vilajuiga").read_anuncios("https://example.test/board")
        self.assertEqual(fetch.call_count, 4)
        self.assertEqual([x["documento_id"] for x in result.anuncios], ["e1", "e2"])
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
