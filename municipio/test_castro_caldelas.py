"""Deterministic tests for Castro Caldelas notice capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.castro_caldelas import CastroCaldelasAdapter
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://castrocaldelas.sedelectronica.gal/preview-document/{doc_id}" title="{title}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Aviso público</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class CastroCaldelasTests(unittest.TestCase):
    def test_adapter_uses_board_contract_for_non_urbanism_notice(self):
        page = '<table>' + _row('11111111-1111-1111-1111-111111111111', 'Aviso de padrón', '02/12/2026') + '</table>'
        from unittest.mock import patch
        from municipio.gestiona_board import BoardResult

        result = BoardResult('https://castrocaldelas.sedelectronica.gal/board/', [], 0, False)
        parsed = parse_rows(page, result.board_url)
        self.assertEqual(parsed[0]['categoria'], 'Anuncios')
        self.assertEqual(parsed[0]['titulo'], 'Aviso de padrón')
        self.assertEqual(parsed[0]['fecha_publicacion'], '2026-12-02')
        with patch('municipio.adapters.castro_caldelas.read_board', return_value=BoardResult(
            'https://castrocaldelas.sedelectronica.gal/board/',
            [{'id': 'gestiona-stable', 'titulo': 'Aviso de padrón', 'categoria': 'Anuncios'}], 0, False
        )):
            captured = CastroCaldelasAdapter('castro-caldelas').read_anuncios(result.board_url)
        self.assertEqual(captured.anuncios[0]['titulo'], 'Aviso de padrón')
        self.assertFalse(captured.truncated)

    def test_shared_reader_collects_all_pages(self):
        board = 'https://castrocaldelas.sedelectronica.gal/board/'
        first = '<table>' + _row('11111111-1111-1111-1111-111111111111', 'Aviso de padrón', '02/12/2026') + '</table>'
        first += '''<a class="more_results" id="pager" href="#" onclick="wicketAjaxGet('?page=next')">Mostrar más</a>'''
        second = '<table>' + _row('22222222-2222-2222-2222-222222222222', 'Bando municipal', '01/12/2026') + '</table>'
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]['fecha_publicacion'], '2026-12-02')
        self.assertEqual(len(requested), 2)


if __name__ == '__main__':
    unittest.main()
