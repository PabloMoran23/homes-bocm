from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.alovera import AloveraAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


def _row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://alovera.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">{procedure}</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
<td class="class_dateFrom">{date}</td></tr>'''


class AloveraAdapterTests(unittest.TestCase):
    def test_adapter_uses_official_shared_gestione_reader(self):
        result = BoardResult("https://alovera.sedelectronica.es/board/", [], 0, False)
        with patch("municipio.adapters.alovera.read_board", return_value=result) as reader:
            actual = AloveraAyuntamientoAdapter("alovera").read_anuncios(
                "https://alovera.sedelectronica.es/board/"
            )
        self.assertIs(actual, result)
        reader.assert_called_once()

    def test_all_categories_and_ajax_pagination_are_preserved(self):
        board = "https://alovera.sedelectronica.es/board/"
        first_row = _row(
            "00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo Público",
            "Selecciones de Personal", "01/12/2026",
        )
        second_row = _row(
            "00000000-0000-0000-0000-000000000002", "Aprobación de ordenanza", "Anuncios",
            "Normativa", "30/11/2026",
        )
        first_page = f'''<table><tbody>{first_row}</tbody></table>
<div class="more_results" id="pager"><button onclick="wicketAjaxGet('/next')">Mostrar más</button></div>'''
        ajax_page = f'''<ajax-response><component id="table"><![CDATA[{second_row}]]></component>
<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'''
        responses = iter((first_page, ajax_page))

        result = read_board(board, fetch=lambda request: next(responses), delay_s=0, sleep=lambda _: None)

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {row["titulo"]: row for row in result.anuncios}
        self.assertEqual(by_title["Convocatoria de empleo"]["categoria"], "Empleo Público")
        self.assertEqual(by_title["Convocatoria de empleo"]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(by_title["Aprobación de ordenanza"]["categoria"], "Anuncios")
        self.assertEqual(by_title["Aprobación de ordenanza"]["procedimiento"], "Normativa")
        self.assertTrue(by_title["Aprobación de ordenanza"]["url"].startswith(
            "https://alovera.sedelectronica.es/preview-document/"
        ))


if __name__ == "__main__":
    unittest.main()
