"""Deterministic contract tests for the Sant Jaume d'Enveja notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.sant_jaume_d_enveja import SantJaumeEnvejaAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://santjaume.eadministracio.cat/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procediment municipal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class SantJaumeEnvejaNoticeTests(unittest.TestCase):
    def test_adapter_reads_non_urbanism_notices(self) -> None:
        adapter = SantJaumeEnvejaAyuntamientoAdapter("sant-jaume-d-enveja")
        page = """<table class="AdvertisementBoardListPanel"><tbody>""" + _row(
            "92215409-ce0d-4b2c-aae7-1d099bcb55b7",
            "Aprovació inicial modificació de crèdit",
            "Pressupost",
            "04/12/2026",
        ) + "</tbody></table>"
        from unittest.mock import patch
        from municipio.adapters import sant_jaume_d_enveja as adapter_module
        from municipio.gestiona_board import BoardResult

        with patch.object(adapter_module, "read_board", return_value=BoardResult(
            "https://santjaume.eadministracio.cat/board/", [{
                "id": "stable", "titulo": "Aprovació inicial modificació de crèdit",
                "categoria": "Pressupost", "fecha_publicacion": "2026-12-04",
            }], 0, False)):
            captured = adapter.read_anuncios("https://santjaume.eadministracio.cat/board/")
        self.assertEqual(captured.anuncios[0]["categoria"], "Pressupost")
        self.assertEqual(captured.anuncios[0]["fecha_publicacion"], "2026-12-04")
        from municipio.gestiona_board import parse_rows
        parsed = parse_rows(page, "https://santjaume.eadministracio.cat/board/")
        self.assertEqual(parsed[0]["categoria"], "Pressupost")

    def test_shared_reader_follows_pagination_and_deduplicates(self) -> None:
        board = "https://santjaume.eadministracio.cat/board/"
        first = (
            '<table class="AdvertisementBoardListPanel">' + _row(
                "92215409-ce0d-4b2c-aae7-1d099bcb55b7", "Bando", "Anuncis", "04/12/2026"
        ) + "</table><a class=\"more_results\" onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>"
        )
        second = '<table>' + _row(
            "50cb02a6-af20-428d-908f-28d2209ad4eb", "Subvenció comerç", "Ajudes i Subvencions", "25/11/2026"
        ) + '</table>'
        visited: list[str] = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, [board, "https://santjaume.eadministracio.cat/next"])
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Anuncis", "Ajudes i Subvencions"})


if __name__ == "__main__":
    unittest.main()
