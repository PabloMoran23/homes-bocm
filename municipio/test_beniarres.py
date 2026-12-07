"""Deterministic tests for Beniarrés' shared Gestiona notice capture."""
from __future__ import annotations

import unittest
import urllib.request
from unittest.mock import patch

from municipio.adapters.beniarres import BeniarresAyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD = "https://beniarres.sedelectronica.es/board/"
FIRST_PAGE = '''
<table><tr><td class="class_name"><a href="/preview-document/11111111-1111-4111-8111-111111111111">Anuncio BOP publicado</a></td>
<td class="class_folderCode">20/2026</td><td class="class_folderName">Selecciones de Personal y Provisiones de Puestos</td>
<td class="class_boardCategory">Empleo Público</td><td class="class_description">Nombramiento y bolsa de trabajo</td>
<td class="class_dateFrom">19/10/2026</td></tr></table>
<a class="more_results" onclick="wicketAjaxGet('../?page=2')">Más publicaciones</a>
'''
SECOND_PAGE = '''
<table><tr><td class="class_name"><a href="/preview-document/22222222-2222-4222-8222-222222222222">Aviso de horario municipal</a></td>
<td class="class_folderCode">31/2026</td><td class="class_folderName">Anuncios</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">Cambio de horario de atención</td>
<td class="class_dateFrom">20/10/2026</td></tr></table>
'''


class BeniarresAdapterTest(unittest.TestCase):
    def test_adapter_delegates_to_shared_reader(self):
        expected = BoardResult(BOARD, [{"titulo": "Aviso"}], 0, False)
        adapter = BeniarresAyuntamientoAdapter("beniarres")
        with patch("municipio.adapters.beniarres.read_board", return_value=expected) as read:
            self.assertIs(adapter.read_anuncios(BOARD), expected)
        read.assert_called_once_with(BOARD)

    def test_employment_notice_and_second_page_are_captured(self):
        requested = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return FIRST_PAGE if len(requested) == 1 else SECOND_PAGE

        adapter = BeniarresAyuntamientoAdapter("beniarres")
        with patch("municipio.adapters.beniarres.read_board") as shared_read:
            from municipio.gestiona_board import read_board
            shared_read.side_effect = lambda url: read_board(
                url, fetch=fake_fetch, delay_s=0, sleep=lambda _: None
            )
            result = adapter.read_anuncios(BOARD)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-10-19")
        self.assertIn("/preview-document/11111111-1111-4111-8111-111111111111", result.anuncios[0]["url"])
        self.assertEqual(result.anuncios[1]["titulo"], "Aviso de horario municipal")
        self.assertEqual(len(requested), 2)
        self.assertEqual(requested[0], BOARD)
        self.assertIn("page=2", requested[1])


if __name__ == "__main__":
    unittest.main()
