"""Deterministic regression coverage for the official Herrera board reader."""
from __future__ import annotations

import unittest
import urllib.request
from unittest.mock import patch

from municipio.adapters.herrera_del_duque import HerreraDelDuqueAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD = "https://herreradelduque.sedelectronica.es/board/"


def row(title: str, document: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="{BOARD}preview-document/{document}">{title}</a></td>
      <td class="class_folderCode">{document}/2026</td>
      <td class="class_folderName">{category}</td>
      <td class="class_boardCategory">Public announcements</td>
      <td class="class_description">{title} description</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def more(token: str) -> str:
    return f'''<div class="more_results"><button onclick="wicketAjaxGet('{token}')">More</button></div>'''


class HerreraBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        first = '<html><table>' + row(
            "ANUNCIO MESA DE CONTRATACIÓN", "11111111-1111-4111-8111-111111111111", "Contrataciones", "04/12/2026"
        ) + '</table>' + more("?page-token=second") + '</html>'
        second = '<html><table>' + row(
            "APROBACIÓN BASES CAMPAÑA NAVIDAD", "22222222-2222-4222-8222-222222222222", "Subvenciones", "25/11/2026"
        ) + '</table></html>'
        calls = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "APROBACIÓN BASES CAMPAÑA NAVIDAD")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-11-25")

    def test_adapter_reads_only_configured_herrera_del_duque_board(self):
        expected = BoardResult(BOARD, [], 0, False)
        adapter = HerreraDelDuqueAyuntamientoAdapter("herrera-del-duque")
        with patch("municipio.adapters.herrera_del_duque.read_board", return_value=expected) as reader:
            result = adapter.read_anuncios(BOARD)
        reader.assert_called_once_with(BOARD)
        self.assertIs(result, expected)


if __name__ == "__main__":
    unittest.main()
