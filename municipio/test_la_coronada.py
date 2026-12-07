"""Deterministic parser and pagination checks for La Coronada's board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.la_coronada import BOARD_URL, parse_notice_page, parse_planning_inventory
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr class="class_row"><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento general</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Publicación municipal</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<a href="/preview-document/' + doc_id + '">Documento</a></tr>'
    )


class LaCoronadaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '<table>' + _row(
            'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
            'Acta de escrutinio', 'Anuncios', '30/11/2026',
        ) + '</table>'
        rows = parse_notice_page(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Acta de escrutinio')
        self.assertEqual(rows[0]['categoria'], 'Anuncios')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-11-30')
        self.assertTrue(rows[0]['id'].startswith('gestiona-'))
        self.assertEqual(rows[0]['url'], 'https://lacoronada.sedelectronica.es/preview-document/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa')

    def test_reader_follows_next_page_and_unions_rows(self):
        first = (
            '<table>' + _row('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'Aviso general', 'Anuncios', '30/11/2026') + '</table>'
            "<a class=\"more_results\" href=\"#\" onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>"
        )
        second = '<ajax-response>' + _row(
            'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', 'Reglamento municipal', 'Normativa', '01/12/2026'
        ) + '</ajax-response>'
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD_URL, delay_s=0, fetch=fetch)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn('https://lacoronada.sedelectronica.es/next', requested)
        self.assertEqual({row['titulo'] for row in result.anuncios}, {'Aviso general', 'Reglamento municipal'})

    def test_planning_inventory_keeps_official_status_and_explicit_date(self):
        fragment = (
            '<li id="enlaceexpediente35252"><span><a '
            'id="identificadordelenlaceaplaneamiento35252" '
            'title="NORMAS SUBSIDIARIAS DE PLANEAMIENTO MUNICIPAL - (fecha publicación A.D. : 01/06/1995)" '
            'onclick="addTab(\'/SITEX/ptofiguras/viewsigcat/35252\',\'Coronada, La\')">NNSS - V</a>'
            '<img title="Vigente" alt="Vigente"></span></li>'
        )
        rows = parse_planning_inventory(fragment)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['id'], 'sitex-la-coronada-35252')
        self.assertEqual(rows[0]['titulo'], 'NORMAS SUBSIDIARIAS DE PLANEAMIENTO MUNICIPAL')
        self.assertEqual(rows[0]['fase'], 'Vigente')
        self.assertEqual(rows[0]['fecha_publicacion'], '1995-06-01')
        self.assertEqual(rows[0]['url_documento'], 'https://sitex.juntaex.es/SITEX/ptofiguras/imprimirinfogeneral/35252')


if __name__ == '__main__':
    unittest.main()
