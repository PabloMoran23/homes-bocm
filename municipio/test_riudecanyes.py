import unittest

from municipio.adapters.riudecanyes import BOARD_URL, ENS_CODE, RiudecanyesAyuntamientoAdapter


class RiudecanyesAnunciosTests(unittest.TestCase):
    def setUp(self):
        self.adapter = RiudecanyesAyuntamientoAdapter("riudecanyes")
        self.pages = {
            0: {
                "currentPage": 0,
                "totalPages": 2,
                "totalEdictes": 2,
                "edictes": [{
                    "id_edicte": "1001",
                    "titol": "Convocatòria de plaça de mestre de llar d'infants",
                    "descripcio": "Procés selectiu municipal.",
                    "data_publicacio": "2026-03-31",
                    "data_retirada": None,
                    "tags": ["ACTIU"],
                    "classificacions": [{
                        "concepte": "Tipus de documents",
                        "categoria": "Publicació",
                        "subcategoria": "Anunci",
                        "tipus": 1,
                    }],
                }],
            },
            1: {
                "currentPage": 1,
                "totalPages": 2,
                "totalEdictes": 2,
                "edictes": [{
                    "id_edicte": "1002",
                    "titol": "Aprovació inicial del POUM",
                    "descripcio": "Informació pública urbanística.",
                    "data_publicacio": "2026-02-04",
                    "data_retirada": "2026-03-06",
                    "tags": ["HISTORIC"],
                    "classificacions": [],
                }],
            },
        }

    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        def fake_get_json(url, params=None):
            if url.endswith("/edictes"):
                self.assertEqual(params["ens"], ENS_CODE)
                return self.pages[params["page"]]
            edicte_id = url.rsplit("/", 1)[-1]
            return {
                "id_edicte": edicte_id,
                "titol": "Convocatòria de plaça de mestre de llar d'infants" if edicte_id == "1001" else "Aprovació inicial del POUM",
                "descripcio": "Text original complet.",
                "data_publicacio": "31/03/2026" if edicte_id == "1001" else "04/02/2026",
                "data_retirada": None if edicte_id == "1001" else "06/03/2026",
                "classificacions": [{
                    "concepte": "Tipus de documents",
                    "categoria": "Publicació",
                    "subcategoria": "Anunci",
                    "tipus": 1,
                }],
                "documents": [{"uuidEdicte": "11111111-1111-4111-8111-111111111111"}],
                "adjunts": [{"titol": "Bases", "url": "https://tauler.seu-e.cat/docs/bases.pdf"}],
            }

        result = self.adapter._read_anuncios(BOARD_URL, get_json=fake_get_json)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(len(result.anuncios), 2)
        first = result.anuncios[0]
        self.assertEqual(first["id"], "etauler-riudecanyes-1001")
        self.assertIn("mestre", first["titulo"])
        self.assertEqual(first["fecha_publicacion"], "2026-03-31")
        self.assertEqual(first["categoria"], "Tipus de documents: Publicació / Anunci")
        self.assertEqual(first["adjuntos_urls"], ["https://tauler.seu-e.cat/docs/bases.pdf"])
        self.assertEqual(first["documentos"][0]["uuidEdicte"], "11111111-1111-4111-8111-111111111111")
        self.assertTrue(all(row["url"].startswith("https://") for row in result.anuncios))

    def test_page_failure_marks_partial_capture(self):
        def failing_second_page(url, params=None):
            if url.endswith("/edictes"):
                if params["page"] == 1:
                    raise OSError("temporary source error")
                return self.pages[0]
            return {"id_edicte": "1001", "titol": "Convocatòria", "classificacions": []}

        result = self.adapter._read_anuncios(BOARD_URL, get_json=failing_second_page)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)

    def test_explicit_empty_board_is_complete(self):
        def empty_board(url, params=None):
            return {"currentPage": 0, "totalPages": 0, "totalEdictes": 0, "edictes": []}

        result = self.adapter._read_anuncios(BOARD_URL, get_json=empty_board)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios, [])


if __name__ == "__main__":
    unittest.main()
