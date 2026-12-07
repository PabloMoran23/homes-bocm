from __future__ import annotations

import unittest
from unittest.mock import patch
from urllib.request import Request

from municipio.adapters.galera import GaleraAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://galera.sedelectronica.es/board/"


def _row(doc_id: str, title: str, published: str, category: str, procedure: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="{BOARD.rstrip('/')}/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-2026/1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicado en el tablón</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


class GaleraAdapterTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_with_original_metadata(self) -> None:
        page = '<table>' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo público",
            "03/12/2026",
            "Personal",
            "Selección de personal",
        ) + "</table>"
        with patch("municipio.adapters.galera.read_board") as reader:
            reader.return_value = object()
            adapter = GaleraAyuntamientoAdapter("galera", config={})
            result = adapter.read_anuncios(BOARD)
            reader.assert_called_once_with(BOARD, insecure_ssl=False, delay_s=0.4)
            self.assertIs(result, reader.return_value)

        rows = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(rows.anuncios), 1)
        notice = rows.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Personal")
        self.assertEqual(notice["procedimiento"], "Selección de personal")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")

    def test_reads_second_wicket_page_and_deduplicates_union(self) -> None:
        first_row = _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo público",
            "03/12/2026",
            "Personal",
            "Selección de personal",
        )
        second_row = _row(
            "22222222-2222-4222-8222-222222222222",
            "Acta de pleno",
            "04/12/2026",
            "Órganos de gobierno",
            "Convocatoria de El Pleno",
        )
        first = (
            '<table class="AdvertisementBoardListPanel">' + first_row + "</table>"
            '<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'../?next=1\',null,null)"></button></div>'
        )
        second = '<table>' + first_row + second_row + "</table>"

        def fake_fetch(request: Request) -> str:
            return first if "board/" in request.full_url else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {notice["titulo"] for notice in result.anuncios},
            {"Convocatoria de empleo público", "Acta de pleno"},
        )
        self.assertEqual(
            {notice["fecha_publicacion"] for notice in result.anuncios},
            {"2026-12-03", "2026-12-04"},
        )


if __name__ == "__main__":
    unittest.main()
