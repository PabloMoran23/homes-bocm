"""Deterministic tests for the shared Gestiona reader configured for Gójar."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.gojar import GojarAyuntamientoAdapter
from municipio.gestiona_board import BoardResult


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://gojar.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">12/2026</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class GojarBoardTests(unittest.TestCase):
    def test_adapter_uses_the_configured_gestiona_board(self):
        self.assertEqual("gojar", GojarAyuntamientoAdapter().slug)
        self.assertEqual("https://gojar.sedelectronica.es", GojarAyuntamientoAdapter().base_url)

    def test_notice_categories_and_ajax_pagination_are_preserved(self):
        first = (
            '<table><tbody>' + _row("11111111-1111-4111-8111-111111111111", "Bando de prueba", "Bandos", "02/12/2026")
            + '</tbody></table><a id="pager" class="more_results" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        final = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row("22222222-2222-4222-8222-222222222222", "Ordenanza de prueba", "Ordenanzas y reglamentos", "01/12/2026")
            + ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else final

        # Exercise the shared pagination contract used by Gojar's adapter.
        from municipio.gestiona_board import read_board
        result: BoardResult = read_board(
            "https://gojar.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None, delay_s=0
        )

        self.assertEqual(2, len(result.anuncios))
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual(["Bandos", "Ordenanzas y reglamentos"], [row["categoria"] for row in result.anuncios])
        self.assertEqual(["2026-12-02", "2026-12-01"], [row["fecha_publicacion"] for row in result.anuncios])
        self.assertTrue(all(row["id"].startswith("gestiona-") for row in result.anuncios))
        self.assertEqual("https://gojar.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111", result.anuncios[0]["url"])


if __name__ == "__main__":
    unittest.main()
