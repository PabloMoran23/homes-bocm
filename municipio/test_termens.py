import unittest

from municipio.adapters.termens import parse_etauler_page, read_etauler


class TermensBoardParserTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_catalog_fields(self):
        payload = {
            "totalPages": 1,
            "currentPage": 1,
            "edictes": [{
                "id_edicte": "12345",
                "titol": "Convocatòria de plaça d'administratiu",
                "descripcio": "Bases del procés selectiu municipal",
                "data_publicacio": "2026-03-04",
                "data_retirada": None,
                "tags": ["ACTIU"],
                "classificacions": [{
                    "concepte": "Tipus de documents",
                    "categoria": "Convocatòria",
                    "subcategoria": "Selecció de personal",
                    "tipus": 1,
                }],
                "documents": [{"uuidEdicte": "doc-1", "uuidDiligencia": "dil-1"}],
                "adjunts": [],
            }],
        }
        rows, page, pages = parse_etauler_page(payload)
        self.assertEqual((page, pages), (1, 1))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "etauler-termens-12345")
        self.assertEqual(rows[0]["categoria"], "Convocatòria")
        self.assertEqual(rows[0]["procedimiento"], "Selecció de personal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertEqual([link["tipo"] for link in rows[0]["documentos"]], ["documento", "diligencia"])
        self.assertTrue(all(link["url"].startswith("https://") for link in rows[0]["documentos"]))
        self.assertIn("Selecció de personal", rows[0]["clasificaciones_originales"][0].values())

    def test_reads_all_archive_pages_and_deduplicates(self):
        calls = []

        def fake_json(url):
            calls.append(url)
            if "/api/edictes/" in url:
                notice_id = url.split("/api/edictes/")[1].split("?")[0]
                return {"id_edicte": notice_id, "classificacions": [], "documents": [], "adjunts": []}
            page = int(url.split("page=")[1])
            # One employment notice and one unrelated budget notice prove the
            # capture does not apply subject/category filters.
            item = {
                "id_edicte": str(page),
                "titol": "Convocatòria de plaça" if page == 1 else "Modificació del pressupost",
                "descripcio": "",
                "data_publicacio": "2026-01-02",
                "data_retirada": None,
                "tags": ["ACTIU"],
                "classificacions": [],
                "documents": [],
                "adjunts": [],
            }
            return {"totalPages": 2, "currentPage": page, "edictes": [item]}

        result = read_etauler(get_json=fake_json)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual([row["documento_id"] for row in result.anuncios], ["1", "2"])
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)
        self.assertTrue(any("Convocatòria" in row["titulo"] for row in result.anuncios))
        self.assertTrue(any("pressupost" in row["titulo"] for row in result.anuncios))
        self.assertEqual(sum("/api/edictes/" in u for u in calls), 2)


if __name__ == "__main__":
    unittest.main()
