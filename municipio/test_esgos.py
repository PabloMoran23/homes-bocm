"""Deterministic tests for Esgos' shared Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://concelloesgos.sedelectronica.gal/board/"


def row(title: str, doc: str, category: str = "", procedure: str = "") -> str:
    cells = [f'<td class="class_name">{title}</td>']
    if category:
        cells.append(f'<td class="class_boardCategory">{category}</td>')
    if procedure:
        cells.append(f'<td class="class_folderName">{procedure}</td>')
    return (
        '<tr><td class="class_name">' + title + '</td>'
        + ''.join(cells[1:])
        + f'<td><a href="/preview-document/{doc}">Documento</a></td></tr>'
    )


class EsgosBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_metadata(self):
        page = '<table>' + row(
            "Lista definitiva de candidatos a xurado", "00000000-0000-0000-0000-000000000001",
            "Padrón e eleccións", "Publicación de listas",
        ) + '</table>'
        notices = parse_rows(page, BOARD)
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["titulo"], "Lista definitiva de candidatos a xurado")
        self.assertEqual(notices[0]["categoria"], "Padrón e eleccións")
        self.assertEqual(notices[0]["procedimiento"], "Publicación de listas")
        self.assertTrue(notices[0]["url"].startswith("https://concelloesgos.sedelectronica.gal/"))

    def test_follows_second_page(self):
        first = (
            '<table>' + row("Bando de limpeza", "00000000-0000-0000-0000-000000000002")
            + '</table><a id="pager" class="more_results" '
            "onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>"
        )
        final = (
            '<table>' + row("Anuncio de obras", "00000000-0000-0000-0000-000000000003")
            + '</table><ajax-response><component id="pager">'
            '&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
            '</component></ajax-response>'
        )
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else final

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(calls, [BOARD, "https://concelloesgos.sedelectronica.gal/next"])


if __name__ == "__main__":
    unittest.main()
