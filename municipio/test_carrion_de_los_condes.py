from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.carrion_de_los_condes import CarrionDeLosCondesAdapter
from municipio.gestiona_board import read_board


BOARD = "https://carriondeloscondes.sedelectronica.es/board/"


def row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://carriondeloscondes.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Secretaría</td>
    <td class="class_boardCategory">Anuncios y bandos</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">01/12/2026</td></tr>'''


class CarrionAnunciosTests(unittest.TestCase):
    def test_adapter_delegates_to_shared_reader(self):
        expected = object()
        with patch("municipio.adapters.carrion_de_los_condes.read_board", return_value=expected) as reader:
            self.assertIs(CarrionDeLosCondesAdapter("carrion-de-los-condes").read_anuncios(BOARD), expected)
        reader.assert_called_once_with(BOARD)

    def test_captures_non_urbanism_notice_and_follows_pagination(self):
        first = '<table>' + row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo público") + '</table>'
        first += '''<div id="pager"><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Más</a></div>'''
        last = '<table>' + row("00000000-0000-0000-0000-000000000002", "Bando de fiestas locales") + '</table>'
        last += '<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        responses = iter([first, last])
        result = read_board(BOARD, fetch=lambda request: next(responses), delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        titles = {notice["titulo"] for notice in result.anuncios}
        self.assertIn("Convocatoria de empleo público", titles)
        self.assertIn("Bando de fiestas locales", titles)
        self.assertEqual({notice["fecha_publicacion"] for notice in result.anuncios}, {"2026-12-01"})


if __name__ == "__main__":
    unittest.main()
