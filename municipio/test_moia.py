from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.moia import MoiaAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class MoiaAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = MoiaAyuntamientoAdapter("moia")

    def test_reads_all_categories_through_shared_reader(self):
        result = BoardResult(
            board_url=self.adapter.BOARD_URL,
            anuncios=[{"id": "notice-1", "titulo": "Convocatòria de personal", "categoria": "Anuncis"}],
            clicks=0,
            truncated=False,
        )
        with patch("municipio.adapters.moia.read_board", return_value=result) as reader:
            actual = self.adapter.read_anuncios(self.adapter.BOARD_URL)
        reader.assert_called_once_with(self.adapter.BOARD_URL)
        self.assertEqual(actual.anuncios[0]["categoria"], "Anuncis")
        self.assertEqual(actual.anuncios[0]["titulo"], "Convocatòria de personal")

    def test_propagates_multiple_page_result_and_truncation(self):
        result = BoardResult(
            board_url=self.adapter.BOARD_URL,
            anuncios=[{"id": "notice-a"}, {"id": "notice-b"}],
            clicks=1,
            truncated=False,
        )
        with patch("municipio.adapters.moia.read_board", return_value=result):
            actual = self.adapter.read_anuncios(self.adapter.BOARD_URL)
        self.assertEqual(actual.clicks, 1)
        self.assertEqual([row["id"] for row in actual.anuncios], ["notice-a", "notice-b"])
        self.assertFalse(actual.truncated)

    def test_shared_reader_follows_second_page(self):
        def row(doc_id: str, title: str) -> str:
            return (
                '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
                '<td class="class_folderCode">EXP-1</td>'
                '<td class="class_boardCategory">Anuncis</td></tr>'
            )

        first = (
            '<table class="AdvertisementBoardListPanel">' + row('11111111-1111-1111-1111-111111111111', 'Edicte urbanístic')
            + '</table><div class="more_results" id="pager"><a onclick="wicketAjaxGet(\'/next\')">Mostrar més</a></div>'
        )
        second = (
            '<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
            + row('22222222-2222-2222-2222-222222222222', 'Convocatòria de personal')
            + '</ajax-response>'
        )
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(self.adapter.BOARD_URL, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r['titulo'] for r in result.anuncios], ['Edicte urbanístic', 'Convocatòria de personal'])


if __name__ == "__main__":
    unittest.main()
