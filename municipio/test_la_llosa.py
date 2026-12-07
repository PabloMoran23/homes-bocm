"""Deterministic tests for the La Llosa Gestiona notice capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.la_llosa import LaLlosaAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">{doc_id[:8]}</td>
<td class="class_folderName">Expediente municipal</td>
<td class="class_boardCategory">{category}</td>
<td class="class_description">Descripción</td>
<td class="class_dateFrom">{date}</td></tr>'''


class LaLlosaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_all_pages(self):
        board_url = "https://lallosa.sedelectronica.es/board/"
        employment = _row(
            "11111111-1111-4111-8111-111111111111",
            "Bases de selección de personal",
            "Empleo Público",
            "26/11/2026",
        )
        planning = _row(
            "22222222-2222-4222-8222-222222222222",
            "Información pública modificación del plan general",
            "Urbanismo",
            "25/11/2026",
        )
        first = (
            '<div id="board"><table><tbody>' + employment +
            '</tbody></table><a class="more_results" id="pager" '
            'onclick="wicketAjaxGet(\'/next\')">Más publicaciones</a></div>'
        )
        second = '<table><tbody>' + planning + '</tbody></table>'
        final = (
            '<ajax-response><component id="rows"><![CDATA[' + second +
            ']]></component><component id="pager">'
            '<![CDATA[<div id="pager" style="display:none"></div>]]>'
            '</component></ajax-response>'
        )
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            if len(requests) == 1:
                return first
            # The AJAX payload includes the new notice row and the hidden pager.
            return final

        result = read_board(board_url, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-26")
        self.assertIn("Urbanismo", [row.get("categoria") for row in result.anuncios])
        self.assertTrue(requests[1].get_header("Wicket-ajax"))

    def test_adapter_uses_shared_gestiona_reader(self):
        adapter = LaLlosaAyuntamientoAdapter("la-llosa")
        self.assertEqual(adapter.base_url, "https://lallosa.sedelectronica.es")
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
