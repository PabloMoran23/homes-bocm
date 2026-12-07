import unittest

from municipio.adapters.alforja import BOARD, read_board


class AlforjaBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        calls = []
        pages = {
            0: {
                "totalEdictes": 2, "totalPages": 2,
                "edictes": [{
                    "id_edicte": "100", "titol": "Convocatòria de plaça d'administratiu",
                    "descripcio": "Borsa de treball", "data_publicacio": "2026-02-03",
                    "data_retirada": "2026-03-03", "tags": ["ACTIU"],
                    "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans"}],
                }],
            },
            1: {
                "totalEdictes": 2, "totalPages": 2,
                "edictes": [{
                    "id_edicte": "101", "titol": "Ordenança fiscal",
                    "descripcio": "Aprovació inicial", "data_publicacio": "2026-01-02",
                    "data_retirada": None, "tags": ["HISTORIC"],
                    "classificacions": [{"concepte": "Matèries", "categoria": "Ordenances i reglaments"}],
                }],
            },
        }

        def fake_get(url, params):
            calls.append((url, params.copy()))
            if url.endswith("/edictes"):
                return pages[params["page"]]
            return {"id_edicte": url.rsplit("/", 1)[-1]}

        result = read_board(BOARD, get_json=fake_get, page_size=1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual([c[1]["page"] for c in calls if c[0].endswith("/edictes")], [0, 1])
        employment = next(row for row in result.anuncios if row["documento_id"] == "100")
        self.assertEqual(employment["titulo"], "Convocatòria de plaça d'administratiu")
        self.assertEqual(employment["categoria"], "Recursos Humans")
        self.assertEqual(employment["fecha_publicacion"], "2026-02-03")
        self.assertTrue(employment["url"].startswith("https://"))

    def test_reports_incomplete_when_page_fails(self):
        def fake_get(url, params):
            if url.endswith("/edictes") and params["page"] == 0:
                return {"totalEdictes": 2, "totalPages": 2, "edictes": [
                    {"id_edicte": "200", "titol": "Avís de tall d'aigua", "tags": ["ACTIU"]},
                ]}
            if url.endswith("/edictes"):
                raise OSError("temporary failure")
            return {}

        result = read_board(BOARD, get_json=fake_get, page_size=1)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
