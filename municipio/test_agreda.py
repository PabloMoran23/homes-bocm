"""Deterministic adapter contract tests for Ágreda's shared Gestiona reader."""
import unittest
from unittest.mock import patch

from municipio.adapters.agreda import AgredaAyuntamientoAdapter
from municipio.gestiona_board import BoardResult


class AgredaAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = AgredaAyuntamientoAdapter("agreda", base_url="https://www.agreda.es/")

    def test_non_urbanism_notice_is_preserved(self):
        notice = {
            "id": "gestiona-agreda-employment-1",
            "url": "https://agreda.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000001",
            "titulo": "Bolsa de empleo de la guardería",
            "categoria": "Selecciones de Personal y Provisiones",
            "fecha_publicacion": "2026-10-10",
        }
        with patch("municipio.adapters.agreda.read_board", return_value=BoardResult(
            "https://agreda.sedelectronica.es/board/", [notice], 0, False
        )) as reader:
            result = self.adapter.read_anuncios("https://agreda.sedelectronica.es/board/")
        reader.assert_called_once_with("https://agreda.sedelectronica.es/board/")
        self.assertEqual([notice], result.anuncios)
        self.assertIn("Selecciones de Personal", result.anuncios[0]["categoria"])

    def test_paginated_capture_retains_union_and_pagination_state(self):
        first = {"id": "stable-1", "titulo": "Bando de fiestas", "url": "https://agreda.sedelectronica.es/a"}
        second = {"id": "stable-2", "titulo": "Reglamento municipal", "url": "https://agreda.sedelectronica.es/b"}
        expected = BoardResult("https://agreda.sedelectronica.es/board/", [first, second], 1, False)
        with patch("municipio.adapters.agreda.read_board", return_value=expected):
            result = self.adapter.read_anuncios(expected.board_url)
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual({"stable-1", "stable-2"}, {row["id"] for row in result.anuncios})


if __name__ == "__main__":
    unittest.main()
