import unittest
from unittest.mock import patch

from municipio.adapters.botarell import (
    BOARD,
    BotarellAyuntamientoAdapter,
)


class BotarellAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = BotarellAyuntamientoAdapter("botarell")

    def test_parse_non_urbanism_notice_preserves_original_category_and_dates(self):
        item = {
            "id_edicte": "123", "titol": "Borsa de treball de peó de neteja",
            "descripcio": "Convocatòria pública de selecció.",
            "data_publicacio": "17/05/2019", "data_retirada": "30/05/2019",
            "tags": ["HISTORIC"],
        }
        detail = {"classificacions": [
            {"concepte": "Matèries", "categoria": "Recursos humans", "subcategoria": "Borses de treball"}
        ], "documents": [{"uuidEdicte": "doc-uuid"}]}
        row = self.adapter.parse_detail(item, detail)
        self.assertEqual(row["id"], "etauler-4303320002-123")
        self.assertEqual(row["fecha_publicacion"], "2019-05-17")
        self.assertEqual(row["fecha_fin"], "2019-05-30")
        self.assertEqual(row["categoria"], ["Matèries / Recursos humans / Borses de treball"])
        self.assertEqual(row["adjuntos"][0]["url"], "https://tauler.seu-e.cat/api/documents/doc-uuid/info?ens=4303320002")

    def test_reader_visits_every_page_and_returns_union(self):
        first = {"totalPages": 2, "edictes": [{"id_edicte": "10", "titol": "Oferta auxiliar",
                 "data_publicacio": "01/02/2024", "tags": ["HISTORIC"], "classificacions": []}]}
        second = {"totalPages": 2, "edictes": [{"id_edicte": "11", "titol": "Aprovació inicial del POUM",
                  "data_publicacio": "02/02/2024", "tags": ["HISTORIC"], "classificacions": []}]}

        def fake_json(url, payload=None):
            if "/api/edictes?" in url:
                self.assertEqual(payload, {"conceptes": [], "cerca": "", "destacat": None, "state": "0"})
                return first if "page=0" in url else second
            eid = url.split("/api/edictes/", 1)[1].split("?", 1)[0]
            return {"id_edicte": eid, "classificacions": [], "documents": [], "adjunts": []}

        archive = '<html><article><h2><a href="https://www.botarell.cat/2019/05/avis/" class="entry-title">Avís municipal</a></h2></article></html>'
        with patch.object(self.adapter, "_get_json", side_effect=fake_json) as get_json, \
             patch.object(self.adapter, "_get_html", return_value=archive):
            result = self.adapter.read_anuncios(BOARD)
        self.assertEqual(len([r for r in result.anuncios if r["fuente_origen"] == "etauler_botarell"]), 2)
        self.assertEqual(get_json.call_count, 4)  # two result pages plus their two detail records
        self.assertTrue(any(r["titulo"] == "Aprovació inicial del POUM" for r in result.anuncios))
        self.assertTrue(any(r["titulo"] == "Avís municipal" for r in result.anuncios))
        self.assertFalse(result.truncated)

    def test_invalid_page_payload_is_rejected(self):
        with self.assertRaises(ValueError):
            self.adapter.parse_list_payload({"edictes": []})


if __name__ == "__main__":
    unittest.main()
