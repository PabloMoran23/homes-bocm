import unittest

from municipio.adapters.campdevanol import collect_pages, parse_notice


class CampdevanolNoticeTests(unittest.TestCase):
    def test_non_urbanism_employment_notice_keeps_source_metadata(self):
        item = {
            "id_edicte": "1703660009_123",
            "titol": "Convocatòria de tècnic/a de cultura",
            "descripcio": "Procés selectiu municipal",
            "data_publicacio": "2026-03-04",
            "data_retirada": "19/03/2026",
            "tags": ["HISTORIC"],
        }
        detail = {"classificacions": [{
            "concepte": "Matèries", "categoria": "Recursos Humans",
            "subcategoria": "Plantilla i Relació llocs de treball", "tipus": 2,
        }]}
        row = parse_notice(item, detail, ["https://files.example.org/notice.pdf"])
        self.assertIn("campdevanol-etauler-", row["id"])
        self.assertEqual(row["titulo"], item["titol"])
        self.assertEqual(row["fecha_publicacion"], "2026-03-04")
        self.assertEqual(row["fecha_fin"], "2026-03-19")
        self.assertEqual(row["categoria"][0]["categoria"], "Recursos Humans")
        self.assertEqual(row["url_adjuntos"], ["https://files.example.org/notice.pdf"])

    def test_collects_all_pages_and_deduplicates(self):
        payloads = {
            0: {"totalPages": 2, "edictes": [{"id_edicte": "a", "titol": "A"}]},
            1: {"totalPages": 2, "edictes": [
                {"id_edicte": "a", "titol": "duplicate"},
                {"id_edicte": "b", "titol": "B"},
            ]},
        }
        rows, visited, truncated = collect_pages(lambda page: payloads[page])
        self.assertEqual([row["id_edicte"] for row in rows], ["a", "b"])
        self.assertEqual(visited, 2)
        self.assertFalse(truncated)

    def test_page_cap_marks_incomplete_archive(self):
        rows, visited, truncated = collect_pages(
            lambda page: {"totalPages": 3, "edictes": [{"id_edicte": str(page)}]},
            max_pages=2,
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(visited, 2)
        self.assertTrue(truncated)


if __name__ == "__main__":
    unittest.main()
