"""Deterministic parser coverage for the Alcaracejos Gestiona board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''
    <tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP/1</td>
    <td class="class_folderName">Procedimiento municipal</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción de {title}</td>
    <td class="class_dateFrom">{date}</td></tr>
    '''


class AlcaracejosBoardTests(unittest.TestCase):
    def test_reads_all_categories_and_follows_pagination(self) -> None:
        first = '<table>' + row(
            '11111111-1111-4111-8111-111111111111',
            'Bando de fiestas', 'Anuncios', '04/12/2026'
        ) + '</table><div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'../?page-token\')">Mostrar más</button></div>'
        second = '<ajax-response><component id="items"><![CDATA[' + '<table>' + row(
            '22222222-2222-4222-8222-222222222222',
            'Aprobación inicial del PGOU', 'Planeamiento urbanístico', '03/12/2026'
        ) + '</table>' + ']]></component></ajax-response>'
        calls: list[Request] = []

        def fetch(request: Request) -> str:
            calls.append(request)
            return first if len(calls) == 1 else second

        result = read_board(
            'https://alcaracejos.sedelectronica.es/board/',
            fetch=fetch,
            sleep=lambda _: None,
            delay_s=0,
        )

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {item['titulo']: item for item in result.anuncios}
        self.assertIn('Bando de fiestas', by_title)  # non-urbanism notice is retained
        self.assertEqual(by_title['Bando de fiestas']['fecha_publicacion'], '2026-12-04')
        self.assertEqual(by_title['Aprobación inicial del PGOU']['categoria'], 'Planeamiento urbanístico')
        self.assertEqual(
            by_title['Aprobación inicial del PGOU']['url'],
            'https://alcaracejos.sedelectronica.es/preview-document/22222222-2222-4222-8222-222222222222',
        )


if __name__ == '__main__':
    unittest.main()
