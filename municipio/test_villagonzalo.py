"""Deterministic tests for Villagonzalo's Gestiona adapter."""
import unittest
from unittest.mock import patch

from municipio.adapters.villagonzalo import VillagonzaloAyuntamientoAdapter
from municipio.gestiona_board import BoardResult


class VillagonzaloAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = VillagonzaloAyuntamientoAdapter("villagonzalo")

    def test_reads_all_notice_categories_and_preserves_pagination_result(self):
        board = "https://ayuntamientodevillagonzalo.sedelectronica.es/board/"
        rows = [
            {"id": "notice-1", "titulo": "Anuncio de la convocatoria", "categoria": "Anuncios"},
            {"id": "notice-2", "titulo": "Bases de selección", "categoria": "Empleo Público"},
        ]
        paginated = BoardResult(board_url=board, anuncios=rows, clicks=1, truncated=False)
        with patch("municipio.adapters.villagonzalo.read_board", return_value=paginated) as reader:
            result = self.adapter.read_anuncios(board)
        reader.assert_called_once_with(board)
        self.assertEqual([r["categoria"] for r in result.anuncios], ["Anuncios", "Empleo Público"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_reports_shared_reader_partial_pagination(self):
        board = "https://ayuntamientodevillagonzalo.sedelectronica.es/board/"
        partial = BoardResult(board_url=board, anuncios=[{"id": "notice-1"}], clicks=60, truncated=True)
        with patch("municipio.adapters.villagonzalo.read_board", return_value=partial):
            result = self.adapter.read_anuncios(board)
        self.assertEqual(result.anuncios, [{"id": "notice-1"}])
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
