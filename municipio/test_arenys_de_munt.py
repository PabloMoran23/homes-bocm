import unittest
from unittest.mock import patch

from municipio.adapters.arenys_de_munt import (
    ArenysDeMuntAyuntamientoAdapter,
    _parse_edicte,
)


class ArenysDeMuntAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = ArenysDeMuntAyuntamientoAdapter("arenys-de-munt")
        self.board = "https://tauler.seu.cat/inici.do?idens=800760009"

    def test_parses_non_urbanism_notice_and_original_classification(self):
        row = _parse_edicte({
            "id_edicte": "20261101090000001",
            "titol": "Convocatòria de plaça d'administratiu",
            "descripcio": "Bases del procés selectiu.",
            "data_publicacio": "03/11/2026",
            "data_retirada": "30/11/2026",
            "tags": ["HISTORIC"],
            "classificacions": [
                {"concepte": "Matèries", "categoria": "Recursos humans", "subcategoria": None},
                {"concepte": "Tipus de documents", "categoria": "Publicació", "subcategoria": "Edicte"},
            ],
        }, self.board)
        self.assertEqual(row["fecha_publicacion"], "2026-11-03")
        self.assertEqual(row["fecha_fin"], "2026-11-30")
        self.assertEqual(row["categoria"], "Recursos humans")
        self.assertEqual(row["procedimiento"], "Publicació / Edicte")
        self.assertTrue(row["id"].startswith("arenys-de-munt-etauler-"))

    def test_reads_every_page_without_category_filter(self):
        pages = {
            0: {
                "totalEdictes": 2, "totalPages": 2, "currentPage": 0,
                "edictes": [{
                    "id_edicte": "20261101090000001", "titol": "Convocatòria de plaça",
                    "descripcio": "Bases del procés selectiu.", "data_publicacio": "2026-11-03",
                    "data_retirada": "2026-11-30", "tags": ["HISTORIC"],
                    "classificacions": [{"concepte": "Matèria", "categoria": "Recursos humans"}],
                }],
            },
            1: {
                "totalEdictes": 2, "totalPages": 2, "currentPage": 1,
                "edictes": [{
                    "id_edicte": "20261102090000002", "titol": "Aprovació inicial del POUM",
                    "descripcio": "Informació pública del planejament.", "data_publicacio": "2026-11-04",
                    "data_retirada": "2026-12-04", "tags": ["ACTIU"],
                    "classificacions": [{"concepte": "Matèria", "categoria": "Urbanisme"}],
                }],
            },
        }
        requested = []

        def fake_post(url, payload):
            requested.append((url, payload))
            page = int(url.split("page=", 1)[1].split("&", 1)[0])
            return pages[page]

        with patch.object(self.adapter, "_post_json", side_effect=fake_post):
            result = self.adapter.read_anuncios(self.board)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertTrue(any("Convocatòria" in row["titulo"] for row in result.anuncios))
        self.assertEqual(len(requested), 2)
        self.assertTrue(all(payload == {"conceptes": [], "cerca": "", "destacat": None, "state": "0"}
                            for _, payload in requested))

    def test_keeps_recovered_rows_when_a_later_page_fails(self):
        first_page = {
            "totalEdictes": 2, "totalPages": 2, "currentPage": 0,
            "edictes": [{
                "id_edicte": "20261101090000001", "titol": "Convocatòria de plaça",
                "data_publicacio": "2026-11-03", "data_retirada": "2026-11-30",
                "classificacions": [],
            }],
        }

        def fake_post(url, payload):
            if "page=1&" in url:
                raise OSError("temporary page failure")
            return first_page

        with patch.object(self.adapter, "_post_json", side_effect=fake_post):
            result = self.adapter.read_anuncios(self.board)

        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
