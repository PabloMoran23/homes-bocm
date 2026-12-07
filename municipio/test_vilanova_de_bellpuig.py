import unittest

from municipio.adapters.vilanova_de_bellpuig import (
    VilanovaDeBellpuigAdapter,
    fetch_notice_pages,
    parse_notice,
    parse_notice_date,
)


class VilanovaDeBellpuigAdapterTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_original_metadata(self):
        row = {
            "id_edicte": "101", "titol": "Convocatòria de personal administratiu",
            "descripcio": "Procés selectiu municipal", "tags": ["ACTIU"],
            "data_publicacio": "2026-03-04", "data_retirada": "2026-03-25",
            "classificacions": [{"concepte": "Matèries", "categoria": "Personal", "subcategoria": None}],
        }
        detail = {"classificacions": row["classificacions"], "documents": [{"uuidEdicte": "doc-1"}], "adjunts": []}
        evidence = '<Evidencia><Parametre nom="EXPEDIENT">RRHH 4/2026</Parametre><Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>'
        parsed = parse_notice(row, detail, evidence)
        self.assertEqual(parsed["id"], "etauler-vilanova-de-bellpuig-101")
        self.assertEqual(parsed["fecha_publicacion"], "2026-03-04")
        self.assertEqual(parsed["fecha_fin"], "2026-03-25")
        self.assertEqual(parsed["categoria"][0]["categoria"], "Personal")
        self.assertEqual(parsed["expediente"], "RRHH 4/2026")
        self.assertIsNone(parsed["procedimiento"])
        self.assertEqual(parsed["adjuntos"][0]["nombre"], "bases.pdf")
        self.assertEqual(parsed["adjuntos"][1]["url"], "https://tauler.seu-e.cat/api/documents/doc-1/info?ens=2524830008")

    def test_reads_all_pages_for_active_and_archive_states(self):
        fixture = {
            ("1", 0): {"currentPage": 0, "totalPages": 2, "edictes": [{"id_edicte": "a", "titol": "Active"}]},
            ("1", 1): {"currentPage": 1, "totalPages": 2, "edictes": [{"id_edicte": "b", "titol": "Active 2"}]},
            ("2", 0): {"currentPage": 0, "totalPages": 2, "edictes": [{"id_edicte": "c", "titol": "Archive"}]},
            ("2", 1): {"currentPage": 1, "totalPages": 2, "edictes": [{"id_edicte": "a", "titol": "Active duplicate"}]},
        }
        visited = []

        def fetch(state, page):
            visited.append((state, page))
            return fixture[(state, page)]

        rows, pages, truncated = fetch_notice_pages(fetch)
        self.assertEqual(visited, [("1", 0), ("1", 1), ("2", 0), ("2", 1)])
        self.assertEqual(pages, 4)
        self.assertFalse(truncated)
        self.assertEqual([row["id_edicte"] for row in rows], ["a", "b", "c"])

    def test_marks_missing_page_as_truncated(self):
        def fetch(state, page):
            if state == "1":
                return {"currentPage": page, "totalPages": 2, "edictes": [{"id_edicte": f"a{page}"}]}
            return {"currentPage": 0, "totalPages": 0, "edictes": []}

        rows, pages, truncated = fetch_notice_pages(fetch, max_pages=1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(pages, 2)
        self.assertTrue(truncated)

    def test_date_normalization_does_not_invent_invalid_dates(self):
        self.assertEqual(parse_notice_date("4/3/2026"), "2026-03-04")
        self.assertIsNone(parse_notice_date("31/2/2026"))
        self.assertIsNone(parse_notice_date(None))

    def test_adapter_supports_shared_project_and_license_contract(self):
        adapter = VilanovaDeBellpuigAdapter("vilanova-de-bellpuig")
        self.assertEqual(adapter.slug, "vilanova-de-bellpuig")
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
