from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = 'https://mejorada.sedelectronica.es/board/'


def row(doc_id: str, title: str, procedure: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + title + '</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class MejoradaBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_metadata(self):
        html = row('11111111-1111-4111-8111-111111111111', 'Aprobación de presupuesto', 'Presupuesto')
        (notice,) = parse_rows(html, BOARD)
        self.assertEqual(notice['titulo'], 'Aprobación de presupuesto')
        self.assertEqual(notice['procedimiento'], 'Presupuesto')
        self.assertEqual(notice['categoria'], 'Anuncios')
        self.assertEqual(notice['fecha_publicacion'], '2026-12-02')
        self.assertTrue(notice['id'].startswith('gestiona-'))

    def test_reads_all_pages_and_deduplicates(self):
        first = (
            '<table>' + row('11111111-1111-4111-8111-111111111111', 'Anuncio laboral', 'Empleo') + '</table>'
            '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next?page=1\')">Más</a>'
        )
        second = '<table>' + row('22222222-2222-4222-8222-222222222222', 'Bando municipal', 'Bandos') + '</table>'
        responses = iter((first, second))
        result = read_board(BOARD, delay_s=0, fetch=lambda request: next(responses), sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x['titulo'] for x in result.anuncios], ['Anuncio laboral', 'Bando municipal'])


if __name__ == '__main__':
    unittest.main()
