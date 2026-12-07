from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://sastago.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_boardCategory">{category}</td></tr>'''


class SastagoBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        page = '<table class="AdvertisementBoardListPanel">' + row(
            'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'Convocatoria de empleo', 'Empleo Público'
        ) + '</table>'
        from municipio.gestiona_board import parse_rows
        notices = parse_rows(page, 'https://sastago.sedelectronica.es/board/')
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]['categoria'], 'Empleo Público')
        self.assertTrue(notices[0]['url'].startswith('https://sastago.sedelectronica.es/preview-document/'))

    def test_reads_more_page_and_deduplicates(self):
        first = '<table class="AdvertisementBoardListPanel">' + row(
            'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'Convocatoria de empleo', 'Empleo Público'
        ) + '''</table><a class="more_results" href="#" onclick="wicketAjaxGet('../?page=2')">Mostrar más</a>'''
        second = row('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', 'Ordenanza fiscal', 'Normativa')
        seen = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board('https://sastago.sedelectronica.es/board/', fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]['categoria'], 'Normativa')


if __name__ == '__main__':
    unittest.main()
