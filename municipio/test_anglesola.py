import unittest

from municipio.adapters.anglesola import (
    collect_all_notices,
    merge_board_results,
    parse_notice_page,
    parse_planning_page,
)
from municipio.gestiona_board import BoardResult


class AnglesolaNoticeParserTests(unittest.TestCase):
    def test_normalizes_non_urbanism_notice_and_source_metadata(self):
        notices, total = parse_notice_page({
            "totalEdictes": 1,
            "edictes": [{
                "id_edicte": "12345",
                "titol": "Convocatòria d'una plaça d'administratiu",
                "descripcio": "Bases del procés selectiu",
                "data_publicacio": "2026-10-03",
                "data_retirada": "2026-10-23",
                "tags": ["ACTIU"],
                "classificacions": [
                    {"concepte": "Matèries", "categoria": "Recursos humans", "subcategoria": "Selecció"},
                    {"concepte": "Procedència", "categoria": "Interna", "subcategoria": "Secretaria"},
                ],
            }],
        })
        self.assertEqual(total, 1)
        self.assertEqual(notices[0]["id"], "etauler-2502730008-12345")
        self.assertEqual(notices[0]["fecha_publicacion"], "2026-10-03")
        self.assertEqual(notices[0]["fecha_fin"], "2026-10-23")
        self.assertEqual(notices[0]["categoria"], "Recursos humans: Selecció")
        self.assertEqual(notices[0]["procedencia"], "Interna: Secretaria")
        self.assertIsNone(notices[0]["procedimiento"])
        self.assertIn("Convocatòria", notices[0]["titulo"])

    def test_reads_all_pages_and_deduplicates_by_stable_id(self):
        pages = {
            0: {"totalEdictes": 3, "edictes": [
                {"id_edicte": "1", "titol": "Aprovació inicial del POUM", "classificacions": [], "tags": ["ACTIU"]},
                {"id_edicte": "2", "titol": "Convocatòria de plaça d'operari", "classificacions": [], "tags": ["ACTIU"]},
            ]},
            1: {"totalEdictes": 3, "edictes": [
                {"id_edicte": "2", "titol": "Convocatòria de plaça d'operari", "classificacions": [], "tags": ["ACTIU"]},
                {"id_edicte": "3", "titol": "Aprovació de bases d'ajut", "classificacions": [], "tags": ["HISTORIC"]},
            ]},
        }
        visited = []

        def list_page(page, size):
            visited.append((page, size))
            return pages[page]

        result = collect_all_notices(
            list_page,
            lambda notice_id: {"classificacions": [], "documents": [], "adjunts": []},
            lambda notice_id: "<Evidencia />",
            lambda document_id: {},
            page_size=2,
        )
        self.assertEqual(visited, [(0, 2), (1, 2)])
        self.assertEqual(len(result.anuncios), 3)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertTrue(any("plaça" in row["titulo"] for row in result.anuncios))

    def test_planning_inventory_parser_preserves_official_source_and_date(self):
        rows, total = parse_planning_page({
            "totals": 1,
            "llistat": [{
                "codi": "654321", "tema": "Modificació de les normes subsidiàries",
                "instrumentca": "Normes subsidiàries", "municipi": "Anglesola",
                "nomComplet": "2026 / 123456 / L", "data": "2026-05-01 00:00:00.0",
                "dataPublicacio": "2026-06-02 00:00:00.0", "vigencia": "SI",
            }],
        })
        self.assertEqual(total, 1)
        self.assertEqual(rows[0]["fecha"], "2026-05-01")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-06-02")
        self.assertEqual(rows[0]["source"], "RPUC")

    def test_merges_official_board_sources_and_deduplicates(self):
        duplicate = {"id": "stable-1", "titulo": "Same notice"}
        extra = {"id": "stable-2", "titulo": "Other source notice"}
        result = merge_board_results(
            BoardResult("https://one.example/board", [duplicate], 2, False),
            BoardResult("https://two.example/board", [duplicate, extra], 1, True),
        )
        self.assertEqual([row["id"] for row in result.anuncios], ["stable-1", "stable-2"])
        self.assertEqual(result.clicks, 3)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
