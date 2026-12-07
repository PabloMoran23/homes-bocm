import unittest

from municipio.adapters.avinyo import parse_notice, parse_planning, read_etauler


class AvinyoEtaulerTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved_with_original_classification(self):
        row = parse_notice({
            "id_edicte": "123", "titol": "Procés selectiu de personal",
            "descripcio": "Convocatòria pública", "data_publicacio": "2026-03-04",
            "data_retirada": "05/04/2026", "tags": ["ACTIU"],
            "classificacions": [{"concepte": "Matèries", "categoria": "Personal"}],
        })
        self.assertEqual(row["id"], "etauler-avinyo-123")
        self.assertEqual(row["fecha_publicacion"], "2026-03-04")
        self.assertEqual(row["fecha_fin"], "2026-04-05")
        self.assertEqual(row["categoria"], "Matèries: Personal")
        self.assertEqual(row["titulo"], "Procés selectiu de personal")

    def test_reads_all_pages_and_deduplicates_without_subject_filter(self):
        calls = []
        pages = {
            0: {"currentPage": 0, "totalPages": 2, "edictes": [
                {"id_edicte": "1", "titol": "Acord de planejament"},
                {"id_edicte": "2", "titol": "Ajut escolar"},
            ]},
            1: {"currentPage": 1, "totalPages": 2, "edictes": [
                {"id_edicte": "2", "titol": "Ajut escolar"},
                {"id_edicte": "3", "titol": "Bando sobre horaris"},
            ]},
        }

        def fake_fetch(url):
            from urllib.parse import parse_qs, urlparse
            page = int(parse_qs(urlparse(url).query)["page"][0])
            calls.append(page)
            return pages[page]

        result = read_etauler(
            "https://tauler.seu-e.cat/inici?idEns=801210007",
            fetch=fake_fetch,
            fetch_detail=lambda url: {},
        )
        self.assertEqual(calls, [0, 1])
        self.assertEqual([r["documento_id"] for r in result.anuncios], ["1", "2", "3"])
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)


class AvinyoPlanningTests(unittest.TestCase):
    def test_planning_rows_keep_only_exact_municipality_from_registry(self):
        rows = parse_planning({"llistat": [
            {"codi": "1", "municipi": "Avinyó", "tema": "POUM", "data": "2013-10-29 00:00:00.0"},
            {"codi": "2", "municipi": "Avinyonet del Penedès", "tema": "Other"},
        ]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "08012")
        self.assertEqual(rows[0]["fecha"], "2013-10-29")


if __name__ == "__main__":
    unittest.main()
