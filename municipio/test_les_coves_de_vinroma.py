"""Deterministic tests for Les Coves de Vinromà's Gestiona board contract."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.les_coves_de_vinroma import LesCovesDeVinromaAdapter
from municipio.gestiona_board import read_board


BOARD = "https://lescovesdevinroma.sedelectronica.es/board/"


def row(doc_id: str, title: str, *, category: str = "Anuncios") -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">1055/2026</td>
      <td class="class_folderName">Autorizaciones</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Notice description</td>
      <td class="class_dateFrom">27/10/2026</td>
    </tr>'''


class LesCovesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self) -> None:
        page = f'''<table>{row(
            "596ec723-04b9-4881-a0e6-64a7b6409883",
            "Habilitación de apertura de establecimientos comerciales",
        )}</table>'''
        result = read_board(BOARD, fetch=lambda request: page, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Habilitación de apertura de establecimientos comerciales")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Autorizaciones")
        self.assertEqual(notice["expediente"], "1055/2026")
        self.assertEqual(notice["fecha_publicacion"], "2026-10-27")
        self.assertEqual(
            notice["url"],
            "https://lescovesdevinroma.sedelectronica.es/preview-document/596ec723-04b9-4881-a0e6-64a7b6409883",
        )

    def test_reads_all_pages_when_gestiona_offers_more(self) -> None:
        first = f'''<table>{row("596ec723-04b9-4881-a0e6-64a7b6409883", "Public notice")}</table>
          <div id="pager"><a class="more_results" href="#" onclick="wicketAjaxGet('/board?more=2'); return false;">More</a></div>'''
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            f'<table>{row("e17a7f61-3000-4b6f-9bea-0a6db4c72b4a", "Second page notice")}</table>'
            ']]></component></ajax-response>'
        )
        pages = [first, second]
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return pages.pop(0)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([a["titulo"] for a in result.anuncios], ["Public notice", "Second page notice"])

    def test_adapter_delegates_to_shared_reader(self) -> None:
        adapter = LesCovesDeVinromaAdapter("les-coves-de-vinroma", base_url=BOARD)
        self.assertEqual(adapter.base_url, BOARD)
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
