from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.altura import AlturaAyuntamientoAdapter
from municipio.gestiona_board import read_board

BOARD = "https://altura.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://altura.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">1/2026</td><td class="class_folderName">Selecciones de Personal</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


def page(contents: str) -> str:
    return '<table class="AdvertisementBoardListPanel">' + contents + '</table>'


class AlturaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        first = page(row("11111111-1111-4111-8111-111111111111", "Bases plaza policía", "30/10/2026"))
        with patch("municipio.adapters.altura.read_board") as reader:
            reader.return_value = read_board(
                BOARD, fetch=lambda request: first, delay_s=0
            )
            adapter = AlturaAyuntamientoAdapter("altura")
            result = adapter.read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Bases plaza policía")
        self.assertEqual(notice["procedimiento"], "Selecciones de Personal")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-10-30")

    def test_reads_multiple_pages_and_deduplicates(self):
        doc_a = "11111111-1111-4111-8111-111111111111"
        doc_b = "22222222-2222-4222-8222-222222222222"
        first = page(row(doc_a, "Aviso municipal", "01/11/2026"))
        first += '<a class="more_results" id="pager" onclick="wicketAjaxGet(\'next-page\')">Más</a>'
        second_row = row(doc_b, "Bases plaza policía", "02/11/2026")
        response = (
            '<ajax-response>'
            f'<component id="rows"><![CDATA[{second_row}]]></component>'
            '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
            '</ajax-response>'
        )
        visited = []

        def fetch(request):
            visited.append(request.full_url)
            return first if len(visited) == 1 else response

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(visited), 2)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso municipal", "Bases plaza policía"])
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
