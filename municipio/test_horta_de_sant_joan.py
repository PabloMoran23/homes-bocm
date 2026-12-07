"""Deterministic tests for Horta de Sant Joan's shared Gestiona board adapter."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.horta_de_sant_joan import HortaDeSantJoanAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD = "https://hortadesantjoan.eadministracio.cat/board/"


def _row(doc_id: str, title: str, expediente: str, day: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Procediment Genèric</td>
      <td class="class_boardCategory">Anuncis</td>
      <td class="class_description">Descripció de {title}</td>
      <td class="class_dateFrom">{day}</td>
    </tr>'''


class HortaDeSantJoanAdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.adapter = HortaDeSantJoanAdapter("horta-de-sant-joan")

    def test_adapter_delegates_to_shared_reader_and_keeps_non_urbanism_notice(self) -> None:
        result = BoardResult(BOARD, [{"id": "stable", "titulo": "Convocatòria Ple Ordinari"}], 0, False)
        with patch("municipio.adapters.horta_de_sant_joan.read_board", return_value=result) as reader:
            captured = self.adapter.read_anuncios(BOARD)
        reader.assert_called_once()
        self.assertEqual(captured.anuncios[0]["titulo"], "Convocatòria Ple Ordinari")
        self.assertFalse(captured.truncated)

    def test_shared_reader_collects_all_rows_across_pages_without_subject_filter(self) -> None:
        first_id = "83bead9e-3b61-47da-8f31-26467a3b4b9e"
        second_id = "c66e9ba5-0c5b-4006-a770-5dbc48a58d17"
        first = (
            '<table class="AdvertisementBoardListPanel"><tbody>'
            + _row(first_id, "Informació pública projecte", "542/2026", "29/10/2026")
            + '</tbody></table><a class="more_results" '
            + "onclick=\"wicketAjaxGet('/next-page',null,null)\">Més</a>"
        )
        second = (
            '<ajax-response>'
            + _row(second_id, "Convocatòria Ple Ordinari", "497/2023", "09/06/2026")
            + '</ajax-response>'
        )
        requests = []

        def fetch(request):
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Informació pública projecte", "Convocatòria Ple Ordinari",
        ])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-10-29")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-06-09")
        self.assertTrue(all(row["id"].startswith("gestiona-") for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
