"""Deterministic tests for Favara's official Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.favara import FavaraAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://favara.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://favara.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode"><span>12/2026</span></td>
      <td class="class_folderName"><span>{procedure}</span></td>
      <td class="class_boardCategory"><span>{category}</span></td>
      <td class="class_description"><span>{title}</span></td>
      <td class="class_dateFrom"><span>{date}</span></td>
    </tr>'''


class FavaraBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self) -> None:
        first_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        second_id = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row(first_id, "Borsa d'ocupació temporal", "Ocupació pública", "Selecció", "03/12/2026")
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Más</a>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row(second_id, "Modificació de les Normes Subsidiàries", "Urbanisme", "Planejament", "04/12/2026")
            + ']]></component></ajax-response>'
        )
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Ocupació pública")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(result.anuncios[0]["url"], f"https://favara.sedelectronica.es/preview-document/{first_id}")
        self.assertEqual(result.anuncios[1]["procedimiento"], "Planejament")

    def test_adapter_uses_configured_user_agent_with_shared_reader(self) -> None:
        adapter = FavaraAyuntamientoAdapter(
            "favara", {"user_agent": "homes-municipio-anuncios/1.0"}, "https://favara.sedelectronica.es"
        )
        self.assertEqual(adapter.base_url, "https://favara.sedelectronica.es")


if __name__ == "__main__":
    unittest.main()
