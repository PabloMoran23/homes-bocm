import unittest
from unittest.mock import patch

from municipio.adapters.ogijares import (
    CULTURE_BOARD, MAIN_BOARD, OgijaresAyuntamientoAdapter,
    parse_planning_inventory,
)
from municipio.gestiona_board import BoardResult


class OgijaresAdapterTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_documents(self):
        page = '''<a href="/preview-document/uuid-1">Memoria de Ordenación</a>
                  <a href="https://example.test/preview-document/no">external</a>'''
        rows = parse_planning_inventory(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["documento_titulo"], "Memoria de Ordenación")
        self.assertTrue(rows[0]["url"].startswith("https://ayuntamientodeogijares.sedelectronica.es/"))

    @patch("municipio.adapters.ogijares.read_board")
    def test_union_reads_each_board_and_preserves_non_urban_notice_and_pagination(self, read):
        read.side_effect = [
            BoardResult(MAIN_BOARD, [{"id": "main-1", "titulo": "Acta de selección de personal"}], 2, False),
            BoardResult(CULTURE_BOARD, [{"id": "culture-1", "titulo": "Programa cultural"}], 1, False),
        ]
        adapter = OgijaresAyuntamientoAdapter("ogijares", {"additional_board_urls": [CULTURE_BOARD]})
        result = adapter.read_anuncios(MAIN_BOARD)
        self.assertEqual([x["id"] for x in result.anuncios], ["main-1", "culture-1"])
        self.assertEqual(result.clicks, 3)
        self.assertFalse(result.truncated)
        self.assertEqual(read.call_count, 2)

    @patch("municipio.adapters.ogijares.read_board")
    def test_any_source_gap_marks_union_truncated(self, read):
        read.side_effect = [BoardResult(MAIN_BOARD, [{"id": "a"}], 60, True),
                            BoardResult(CULTURE_BOARD, [], 0, False)]
        result = OgijaresAyuntamientoAdapter("ogijares", {"additional_board_urls": [CULTURE_BOARD]}).read_anuncios(MAIN_BOARD)
        self.assertTrue(result.truncated)

    @patch("municipio.adapters.ogijares.read_board")
    def test_failed_secondary_board_keeps_main_rows_and_marks_truncated(self, read):
        read.side_effect = [BoardResult(MAIN_BOARD, [{"id": "a"}], 0, False), OSError("offline")]
        result = OgijaresAyuntamientoAdapter("ogijares", {"additional_board_urls": [CULTURE_BOARD]}).read_anuncios(MAIN_BOARD)
        self.assertEqual([x["id"] for x in result.anuncios], ["a"])
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
