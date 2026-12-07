"""Deterministic tests for Piñor's shared Gestiona board configuration."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.pinor import PinorAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
        '<td class="class_folderCode">1/2026</td><td class="class_folderName">Avisos</td>'
        '<td class="class_boardCategory">Anuncios</td><td class="class_description">Detalle</td>'
        '<td class="class_dateFrom">01/12/2026</td></tr>'
    )


class PinorBoardTests(unittest.TestCase):
    def test_adapter_keeps_non_urbanism_notice(self):
        adapter = PinorAyuntamientoAdapter("pinor")
        record = {
            "id": "gestiona-stable", "titulo": "Convocatoria de empleo",
            "categoria": "Emprego", "url": "https://pinor.sedelectronica.gal/preview-document/id",
        }
        with patch("municipio.adapters.pinor.read_board") as reader:
            reader.return_value.anuncios = [record]
            reader.return_value.clicks = 0
            reader.return_value.truncated = False
            result = adapter.read_anuncios("https://pinor.sedelectronica.gal/board/")
        self.assertEqual([record], result.anuncios)
        reader.assert_called_once()

    def test_reader_collects_multiple_pages_and_deduplicates(self):
        first = (
            '<div class="AdvertisementBoardListPanel"><table>' + _row("11111111-1111-1111-1111-111111111111", "Bases")
            + '</table></div><div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'/next\')">Máis</button></div>'
        )
        second = '<ajax-response>' + _row("22222222-2222-2222-2222-222222222222", "Bando") + '</ajax-response>'
        responses = iter([first, second])
        result = read_board(
            "https://pinor.sedelectronica.gal/board/", delay_s=0,
            fetch=lambda request: next(responses),
        )
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual(["Bases", "Bando"], [row["titulo"] for row in result.anuncios])
        self.assertEqual("2026-12-01", result.anuncios[0]["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
