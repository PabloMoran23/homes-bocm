from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.daroca import DarocaAyuntamientoAdapter
from municipio.gestiona_board import BoardResult


PAGE_ONE = '''<table><tr>
<td class="class_name"><a href="https://daroca.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111">Aviso de corte de agua</a></td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Avisos</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">Corte de agua en la calle Mayor</td>
<td class="class_dateFrom">05/12/2026</td></tr>
<a class="more_results" onclick="wicketAjaxGet('/next-page')">Mostrar más</a></table>'''
PAGE_TWO = '''<table><tr>
<td class="class_name"><a href="https://daroca.sedelectronica.es/preview-document/22222222-2222-4222-8222-222222222222">Aprobación inicial del plan</a></td>
<td class="class_folderCode">URB-2</td><td class="class_folderName">Planeamiento</td>
<td class="class_boardCategory">Urbanismo</td><td class="class_description">Exposición pública</td>
<td class="class_dateFrom">06/12/2026</td></tr></table>'''


class DarocaAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = DarocaAyuntamientoAdapter(
            slug="daroca", base_url="https://daroca.sedelectronica.es/"
        )

    def test_reads_non_urbanism_notice_through_shared_reader(self):
        expected = BoardResult(
            board_url="https://daroca.sedelectronica.es/board/",
            anuncios=[{"id": "notice-1", "titulo": "Aviso de corte de agua", "categoria": "Anuncios"}],
            clicks=0,
            truncated=False,
        )
        with patch("municipio.adapters.daroca.read_board", return_value=expected) as read:
            result = self.adapter.read_anuncios(expected.board_url)
        read.assert_called_once_with(expected.board_url)
        self.assertEqual(result.anuncios[0]["titulo"], "Aviso de corte de agua")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")

    def test_shared_reader_handles_multiple_pages(self):
        from municipio.gestiona_board import read_board

        responses = iter([PAGE_ONE, PAGE_TWO])
        result = read_board(
            "https://daroca.sedelectronica.es/board/",
            fetch=lambda request: next(responses),
            sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r["titulo"] for r in result.anuncios], [
            "Aviso de corte de agua", "Aprobación inicial del plan"
        ])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-05")
        self.assertEqual(result.anuncios[1]["categoria"], "Urbanismo")


if __name__ == "__main__":
    unittest.main()
