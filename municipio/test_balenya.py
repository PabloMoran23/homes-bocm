import unittest

from municipio.adapters.balenya import BalenyaAyuntamientoAdapter, BOARD_URL, ENS_ID


class BalenyaAdapterTests(unittest.TestCase):
    def test_notice_parser_preserves_employment_notice_and_source_metadata(self):
        listing = {
            "id_edicte": f"{ENS_ID}_notice-17",
            "titol": "Acta del procés selectiu d'una plaça de tècnic municipal",
            "descripcio": "Acta de selecció",
            "tags": ["HISTORIC"],
            "data_publicacio": "2026-11-18",
            "data_retirada": "2026-11-30",
        }
        detail = {
            "classificacions": [
                {"concepte": "Tipus de Document", "categoria": "Acta", "subcategoria": None, "tipus": 1},
                {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Selecció", "tipus": 2},
                {"concepte": "Procedència", "categoria": "Interna", "subcategoria": "Àrea RRHH", "tipus": 3},
            ],
            "documents": [{"uuidEdicte": "abc-uuid", "uuidDiligencia": None}],
        }
        row = BalenyaAyuntamientoAdapter.parse_notice(listing, detail)
        self.assertIn("procés selectiu", row["titulo"])
        self.assertEqual("2026-11-18", row["fecha_publicacion"])
        self.assertEqual("2026-11-30", row["fecha_fin"])
        self.assertEqual("Recursos Humans", row["categoria"][1]["categoria"])
        self.assertEqual("Interna", row["procedimiento"][0]["categoria"])
        self.assertTrue(row["adjuntos"][0]["url"].startswith("https://"))
        self.assertTrue(row["id"].startswith("etauler-balenya-"))

    def test_reader_visits_all_pages_and_deduplicates(self):
        calls = []
        first = {
            "totalEdictes": 2,
            "edictes": [{"id_edicte": "one", "titol": "Acta de selección", "data_publicacio": "2026-01-02", "descripcio": "", "tags": ["HISTORIC"]}],
        }
        second = {
            "totalEdictes": 2,
            "edictes": [
                {"id_edicte": "one", "titol": "Acta de selección", "data_publicacio": "2026-01-02", "descripcio": "", "tags": ["HISTORIC"]},
                {"id_edicte": "two", "titol": "Projecte d'urbanització", "data_publicacio": "2026-02-03", "descripcio": "", "tags": ["ACTIU"]},
            ],
        }

        def fake_fetch(url):
            calls.append(url)
            if "/edictes?page=0&" in url:
                return first
            if "/edictes?page=1&" in url:
                return second
            return {"classificacions": [], "documents": [], "adjunts": []}

        adapter = BalenyaAyuntamientoAdapter("balenya")
        result = adapter.read_anuncios(BOARD_URL, fetch_json=fake_fetch, page_size=1)
        self.assertEqual(2, len(result.anuncios))
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual({"one", "two"}, {row["documento_id"] for row in result.anuncios})
        self.assertTrue(any("page=1" in url for url in calls))

    def test_project_parser_uses_rpuc_explicit_dates_and_municipality(self):
        listing = [{"codi": "290565", "municipi": "Balenyà", "instrumentca": "Modificació", "vigencia": "SI"}]
        detail = {
            "municipi": "Balenyà",
            "tema": "Modificació puntual de les Normes subsidiàries",
            "tipologiaCA": "Modificació normes subsidiàries",
            "dataPublicacio": "2025-11-21",
            "dataAprovacio": "2025-10-15",
            "documents": [{"idDocument": 667866, "nomDocument": "Acord.pdf"}],
        }
        [project] = BalenyaAyuntamientoAdapter.parse_projects(listing, {"290565": detail})
        self.assertEqual("balenya-rpuc-290565", project["id"])
        self.assertEqual("2025-11-21", project["fecha_publicacion"])
        self.assertEqual("2025-10-15", project["fecha_aprob"])
        self.assertIsNone(project["fecha"])
        self.assertEqual("667866", str(project["documentos"][0]["documento_id"]))


if __name__ == "__main__":
    unittest.main()
