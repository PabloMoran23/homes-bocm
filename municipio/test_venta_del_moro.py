from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, description: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://ventadelmoro.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">{description}</td>
    <td class="class_dateFrom">02/12/2026</td></tr>'''


class VentaDelMoroBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self):
        first = '<table>' + _row('11111111-1111-1111-1111-111111111111', 'ANUNCIO DE EMPLEO', 'Convocatoria de empleo público') + '</table>'
        result = read_board(
            'https://ventadelmoro.sedelectronica.es/board/',
            fetch=lambda request: first,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice['categoria'], 'Anuncios')
        self.assertEqual(notice['procedimiento'], 'Procedimiento Genérico')
        self.assertEqual(notice['descripcion'], 'Convocatoria de empleo público')
        self.assertEqual(notice['fecha_publicacion'], '2026-12-02')
        self.assertIn('preview-document/11111111-1111-1111-1111-111111111111', notice['url'])

    def test_follows_multiple_pages(self):
        page_one = (
            '<table>' + _row('11111111-1111-1111-1111-111111111111', 'Aviso 1', 'Primera página')
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        page_two = '<table>' + _row('22222222-2222-2222-2222-222222222222', 'Aviso 2', 'Segunda página') + '</table>'
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return page_one if len(calls) == 1 else page_two

        result = read_board(
            'https://ventadelmoro.sedelectronica.es/board/', fetch=fake_fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(calls[1], 'https://ventadelmoro.sedelectronica.es/next-page')


if __name__ == '__main__':
    unittest.main()
