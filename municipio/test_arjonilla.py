"""Regression coverage for Arjonilla's shared Gestiona notice reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


FIRST = '''<table><tr><td class="class_name">Anuncio de información pública</td>
<td class="class_folderCode">EXP-1</td><td class="class_description">Consulta pública</td>
<td><a href="/preview-document/11111111-1111-4111-8111-111111111111">Documento</a></td></tr></table>
<a class="more_results" href="#" onclick="wicketAjaxGet('/board/more?page=1')">Mostrar más</a>'''
SECOND = '''<table><tr><td class="class_name">Convocatoria de empleo público</td>
<td class="class_folderCode">EXP-2</td><td class="class_boardCategory">Empleo Público</td>
<td><a href="/preview-document/22222222-2222-4222-8222-222222222222">Documento</a></td></tr></table>'''

# Shape copied from the publicly served Gestiona board (UUIDs are stable public
# document identifiers). This exercises the real row parser without network IO.
OFFICIAL_ROW = '''<table class="AdvertisementBoardListPanel"><tr>
<td class="class_name"><a href="/preview-document/c35619ba-a70d-47d3-874a-caba170b5c85">EDICTO DE NOTIFICACIÓN COLECTIVA</a></td>
<td class="class_folderCode">1433/2026</td><td class="class_folderName">Padrón Fiscal</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">Exposición al público y cobro.</td>
<td class="class_dateFrom">04/12/2026</td><td class="class_endDate">18/12/2026</td></tr></table>'''


class ArjonillaBoardTests(unittest.TestCase):
    def test_parses_official_board_row_and_document_identity(self):
        from municipio.gestiona_board import parse_rows

        row, = parse_rows(OFFICIAL_ROW, 'https://arjonilla.sedelectronica.es/board/')
        self.assertEqual(row['documento_id'], 'c35619ba-a70d-47d3-874a-caba170b5c85')
        self.assertEqual(row['url'], 'https://arjonilla.sedelectronica.es/preview-document/c35619ba-a70d-47d3-874a-caba170b5c85')
        self.assertEqual(row['fecha_publicacion'], '2026-12-04')
        self.assertEqual(row['fecha_fin'], '2026-12-18')
        self.assertEqual(row['expediente'], '1433/2026')
        self.assertEqual(row['categoria'], 'Anuncios')

    def test_reads_multiple_pages_and_keeps_non_urbanism_notice(self):
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return FIRST if len(calls) == 1 else SECOND

        result = read_board('https://arjonilla.sedelectronica.es/board/', fetch=fetch, sleep=lambda _: None)

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.anuncios[0]['titulo'], 'Anuncio de información pública')
        self.assertEqual(result.anuncios[0]['expediente'], 'EXP-1')
        self.assertEqual(result.anuncios[1]['titulo'], 'Convocatoria de empleo público')
        self.assertEqual(len({row['id'] for row in result.anuncios}), 2)

    def test_mid_pagination_network_failure_returns_rows_as_truncated(self):
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            if len(calls) == 1:
                return FIRST
            raise OSError('simulated unavailable continuation page')

        result = read_board('https://arjonilla.sedelectronica.es/board/', fetch=fetch, sleep=lambda _: None)

        self.assertEqual(result.clicks, 0)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]['expediente'], 'EXP-1')


if __name__ == '__main__':
    unittest.main()
