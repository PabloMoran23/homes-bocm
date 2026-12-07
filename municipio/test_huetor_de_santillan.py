"""Deterministic tests for Huétor de Santillán's shared Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://huetordesantillan.sedelectronica.es/board/"


def _row(document_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + document_id + '">'
        + title
        + '</a></td><td class="class_folderCode">12/2026</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Publicado en el tablón</td>'
        '<td class="class_dateFrom">05/12/2026</td></tr>'
    )


class HuetorBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        # A public census notice is not an urbanism record; the shared reader must
        # capture it just like any other board item.
        page = '<table><tbody>' + _row(
            "11111111-1111-4111-8111-111111111111", "Censo electoral", "Anuncios"
        ) + '</tbody></table>'

        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Censo electoral")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-05")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(
            notice["url"],
            "https://huetordesantillan.sedelectronica.es/preview-document/"
            "11111111-1111-4111-8111-111111111111",
        )

    def test_reads_all_pages_and_deduplicates_repeated_rows(self):
        first = (
            '<table><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Aviso municipal")
            + '</tbody></table><div id="pager" class="more_results" '
            'onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</div>'
        )
        second_row = (
            _row("11111111-1111-4111-8111-111111111111", "Aviso municipal")
            + _row("22222222-2222-4222-8222-222222222222", "Convocatoria de empleo")
        )
        # Wicket returns changed components as XML-escaped HTML. The pager is
        # explicitly hidden in the response to signal the final page.
        second = (
            '<ajax-response>'
            '<component id="results">' + second_row.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") + '</component>'
            '<component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;</component>'
            '</ajax-response>'
        )
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Aviso municipal", "Convocatoria de empleo"])
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
