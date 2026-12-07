"""Deterministic tests for the Villanueva de Tapia Gestiona board setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD_URL = "https://villanuevadetapia.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Descripción de la fuente</td>'
        '<td class="class_dateFrom">19/10/2026</td></tr>'
    )


class GestionaBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_metadata(self) -> None:
        page = (
            '<table>'
            + _row("11111111-1111-4111-8111-111111111111", "Campaña de sacrificio", "Anuncios")
            + "</table>"
        )
        result = read_board(BOARD_URL, fetch=lambda request: page, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Campaña de sacrificio")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["fecha_publicacion"], "2026-10-19")
        self.assertEqual(
            notice["url"],
            "https://villanuevadetapia.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111",
        )

    def test_reads_next_page_until_wicket_marks_pager_hidden(self) -> None:
        first = (
            '<table>'
            + _row("11111111-1111-4111-8111-111111111111", "Aviso municipal")
            + '</table><a id="more" class="more_results" '
            + "onclick=\"wicketAjaxGet('/next-page')\">Mostrar más</a>"
        )
        second_row = _row("22222222-2222-4222-8222-222222222222", "Convocatoria de empleo")
        second = (
            '<ajax-response><component id="rows">'
            + second_row.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            + '</component><component id="more">'
            + '&lt;div id="more" style="display:none"&gt;&lt;/div&gt;'
            + "</component></ajax-response>"
        )
        visited: list[str] = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD_URL, fetch=fetch, delay_s=0)
        self.assertEqual(visited, [BOARD_URL, "https://villanuevadetapia.sedelectronica.es/next-page"])
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)


if __name__ == "__main__":
    unittest.main()
