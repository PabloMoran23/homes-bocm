"""Deterministic tests for Huete's official Gestiona notice board configuration."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


def row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class HueteBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urban_notice(self):
        first = (
            '<table>' + row('54e1ab28-b5ac-46c1-a0d6-239e0a8eb715', 'Convocatoria de empleo') + '</table>'
            '<a class="more_results" onclick="wicketAjaxGet(\'/board/page-one\')">Mostrar más</a>'
        )
        second = '<table>' + row('bc2e0e33-8867-48d0-81b4-bd93c6d2b3a0', 'Aprobación inicial') + '</table>'
        responses = iter((first, second))
        requested = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return next(responses)

        result = read_board('https://huete.sedelectronica.es/board/', fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(any('empleo' in item['titulo'].lower() for item in result.anuncios))
        self.assertTrue(all(item['id'].startswith('gestiona-') for item in result.anuncios))


if __name__ == '__main__':
    unittest.main()
