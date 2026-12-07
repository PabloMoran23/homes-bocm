"""Deterministic tests for Galaroza's shared Gestiona board capture."""
from __future__ import annotations

import html
import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://galaroza.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/'
        f'{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Publicación municipal</td>'
        '<td class="class_dateFrom">05/11/2026</td></tr>'
    )


class GalarozaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_original_category(self):
        document_id = "57281ff6-8a77-415d-b218-cb45dabf47c7"
        page = _row(document_id, "ACTA DEL PLENO 2026-0003", "Órganos de gobierno")
        result = read_board(
            BOARD,
            fetch=lambda request: page,
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "ACTA DEL PLENO 2026-0003")
        self.assertEqual(notice["categoria"], "Órganos de gobierno")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-05")
        self.assertEqual(
            notice["url"],
            f"https://galaroza.sedelectronica.es/preview-document/{document_id}",
        )

    def test_follows_all_exposed_pages_and_deduplicates(self):
        first_id = "57281ff6-8a77-415d-b218-cb45dabf47c7"
        second_id = "7743f221-6619-4e20-b971-87be065e67bb"
        first = (
            f'<div id="pager">{_row(first_id, "ACTA DEL PLENO", "Órganos de gobierno")}'
            '<a class="more_results" onclick="wicketAjaxGet(\'/board?cursor=2\')">Más</a></div>'
        )
        second_rows = _row(second_id, "BANDO CAMPAÑA MATANZA", "Bandos")
        second = (
            '<ajax-response><component id="rows">'
            f'{html.escape(second_rows)}'
            '</component><component id="pager">'
            '&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
            '</component></ajax-response>'
        )
        seen = []

        def fetch(request: urllib.request.Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(
            {notice["titulo"] for notice in result.anuncios},
            {"ACTA DEL PLENO", "BANDO CAMPAÑA MATANZA"},
        )


if __name__ == "__main__":
    unittest.main()
