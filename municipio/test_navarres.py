"""Deterministic tests for Navarrés announcement capture configuration."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = 'https://navarres.sedelectronica.es/board/'


def row(document_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento general</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción publicada</td>'
        '<td class="class_dateFrom">01/12/2026</td>'
        '<td><a href="/preview-document/' + document_id + '">Documento</a></td></tr>'
    )


class NavarresAnnouncementTests(unittest.TestCase):
    def test_reads_all_pages_and_retains_non_urbanism_notice(self):
        doc1 = '00000000-0000-0000-0000-000000000001'
        doc2 = '00000000-0000-0000-0000-000000000002'
        first = (
            row(doc1, 'Bases bolsa educadora escuela infantil', 'Empleo Público')
            + '<div class="more_results" id="pager"><a onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a></div>'
        )
        second = row(doc2, 'Corte temporal de calle por trabajos', 'Avisos')
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        notice = next(item for item in result.anuncios if item['documento_id'] == doc2)
        self.assertEqual(notice['titulo'], 'Corte temporal de calle por trabajos')
        self.assertEqual(notice['categoria'], 'Avisos')
        self.assertEqual(notice['fecha_publicacion'], '2026-12-01')
        self.assertTrue(notice['url'].startswith('https://navarres.sedelectronica.es/preview-document/'))


if __name__ == '__main__':
    unittest.main()
