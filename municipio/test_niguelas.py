"""Deterministic tests for the Nigüelas Gestiona notice-board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://niguelas.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name"><a href="https://niguelas.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">12/2026</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">02/12/2026</td></tr>'''


class NiguelasBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        rows = read_board(
            BOARD,
            fetch=lambda request: '<table>' + _row('11111111-1111-4111-8111-111111111111', 'Lista de electores') + '</table>',
            sleep=lambda _: None,
        ).anuncios
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Lista de electores")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["url"], "https://niguelas.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reads_next_page_when_present(self):
        first = '<table>' + _row('11111111-1111-4111-8111-111111111111', 'Anuncio inicial') + '</table>' + '''
          <div id="pager"><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a></div>'''
        second = '<table>' + _row('22222222-2222-4222-8222-222222222222', 'Aviso general') + '</table>'
        visited: list[str] = []

        def fake_fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if request.full_url == BOARD else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Anuncio inicial", "Aviso general"])


if __name__ == "__main__":
    unittest.main()
