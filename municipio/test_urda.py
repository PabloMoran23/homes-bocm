"""Deterministic contract tests for the Urda Gestiona board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">{doc_id[:4]}/2026</td>
    <td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">Bandos</td>
    <td class="class_description">Aviso municipal</td>
    <td class="class_dateFrom">06/12/2026</td></tr>'''


class GestionaPaginationTests(unittest.TestCase):
    def test_reads_all_pages_and_preserves_non_urbanism_notice(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = f'''<table class="AdvertisementBoardListPanel"><tbody>{_row(first_id, "Bando de corte de agua")}</tbody></table>
        <div class="more_results" id="pager"><button onclick="wicketAjaxGet('../?page=2')">Mostrar más</button></div>'''
        second = f'''<ajax-response><component id="table"><![CDATA[{_row(second_id, "Subvención municipal")}]]></component>
        <component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'''
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://urda.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Bando de corte de agua", "Subvención municipal"])
        self.assertEqual(result.anuncios[0]["categoria"], "Bandos")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-06")
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
