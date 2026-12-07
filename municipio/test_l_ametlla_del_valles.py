import unittest

from municipio.adapters.l_ametlla_del_valles import read_etauler_archive


class _Response:
    def __init__(self, payload):
        self.payload = payload
        self.url = "https://tauler.seu-e.cat/api/edictes"

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


class AmetllaArchiveTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self):
        pages = {
            0: {
                "totalPages": 2,
                "currentPage": 0,
                "totalEdictes": 2,
                "edictes": [{
                    "id_edicte": "1001",
                    "titol": "Convocatòria de plaça d'administratiu",
                    "descripcio": "Selecció de personal municipal",
                    "data_publicacio": "03/11/2026",
                    "data_retirada": "03/12/2026",
                    "tags": ["HISTORIC"],
                    "classificacions": [{
                        "concepte": "Matèries",
                        "categoria": "Recursos Humans",
                        "subcategoria": "Selecció de personal",
                        "tipus": 2,
                    }],
                }],
            },
            1: {
                "totalPages": 2,
                "currentPage": 1,
                "totalEdictes": 2,
                "edictes": [{
                    "id_edicte": "1002",
                    "titol": "Aprovació inicial de modificació del POUM",
                    "descripcio": "Informació pública del planejament",
                    "data_publicacio": "2026-11-12",
                    "data_retirada": None,
                    "tags": ["HISTORIC"],
                    "classificacions": [],
                }],
            },
        }
        requested = []

        def fake_get(url, *, params, timeout, headers):
            requested.append(params["page"])
            return _Response(pages[params["page"]])

        result = read_etauler_archive(fetch=fake_get)

        self.assertEqual(requested, [0, 1])
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        employment = result.anuncios[0]
        self.assertEqual(employment["titulo"], "Convocatòria de plaça d'administratiu")
        self.assertEqual(employment["categoria"], "Matèries: Recursos Humans: Selecció de personal")
        self.assertEqual(employment["fecha_publicacion"], "2026-11-03")
        self.assertEqual(employment["fecha_fin"], "2026-12-03")
        self.assertTrue(employment["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
