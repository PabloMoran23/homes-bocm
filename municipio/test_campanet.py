from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.campanet import parse_planning_inventory
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procediment</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Publicació municipal</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '">document</a></tr>'
    )


def _page(row: str, more: str | None = None) -> str:
    link = '' if more is None else (
        '<a id="pager" class="more_results" onclick="wicketAjaxGet(\'' + more + '\')">Més</a>'
    )
    return '<table>' + row + '</table>' + link


class CampanetNoticeTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_all_pages(self):
        ids = (
            '11111111-1111-4111-8111-111111111111',
            '22222222-2222-4222-8222-222222222222',
            '33333333-3333-4333-8333-333333333333',
        )
        pages = {
            'https://campanet.sedelectronica.es/board/': _page(
                _row(ids[0], 'Convocatòria de personal', 'Ocupació pública'), '/next-1'
            ),
            'https://campanet.sedelectronica.es/next-1': (
                '<ajax-response><component id="results"><![CDATA['
                + _page(_row(ids[1], 'Aprovació de pressupost', 'Hisenda i pressupost'), '/next-2')
                + ']]></component></ajax-response>'
            ),
            'https://campanet.sedelectronica.es/next-2': (
                '<ajax-response><component id="results"><![CDATA['
                + _row(ids[2], 'Bando de fiestas', 'Anuncis')
                + ']]></component><component id="pager">'
                '&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
                '</component></ajax-response>'
            ),
        }
        visited: list[str] = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return pages[request.full_url]

        result = read_board(
            'https://campanet.sedelectronica.es/board/',
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(visited), 3)
        self.assertIn('Ocupació pública', [item.get('categoria') for item in result.anuncios])
        self.assertIn('Convocatòria de personal', [item.get('titulo') for item in result.anuncios])

    def test_planning_inventory_is_separate_and_has_stable_ids(self):
        html = '''<section class="multimedia multimedia--documents">
          <div class="px-4"><h3>Modificació puntual NNSS del Carrer Major</h3>
          <span>15/10/2020</span><a download href="/sites/cilma_campanet/files/plan.pdf">PDF</a></div>
        </section>'''
        first = parse_planning_inventory(html)
        second = parse_planning_inventory(html)
        self.assertEqual(first, second)
        self.assertEqual(first[0]['fecha_documento'], '2020-10-15')
        self.assertEqual(first[0]['url_documento'], 'https://ajcampanet.net/sites/cilma_campanet/files/plan.pdf')


if __name__ == '__main__':
    unittest.main()
