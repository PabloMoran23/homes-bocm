from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.onzonilla import OnzonillaAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc: str, title: str) -> str:
    return (f'<tr><td class="class_name">{title}</td>'
            '<td class="class_folderCode">EXP-1</td>'
            '<td class="class_folderName">Procedimiento</td>'
            '<td class="class_boardCategory">Anuncios</td>'
            '<td class="class_description">Descripción</td>'
            '<td class="class_dateFrom">02/12/2026</td>'
            f'<td><a href="/preview-document/{doc}">Ver</a></td></tr>')


def _page(row: str, more: str) -> str:
    return ('<html><table>' + row + '</table>' +
            f'<a id="more" class="more_results" href="#" onclick="wicketAjaxGet(\'{more}\')">Más</a></html>')


class OnzonillaAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        doc = '9189beba-9e70-464c-812e-6b24a7fdae2b'
        html = _page(_row(doc, 'Anuncio de información pública'), '/next')
        from municipio.gestiona_board import parse_rows
        row = parse_rows(html, 'https://ayuntamientodeonzonilla.sedelectronica.es/board/')[0]
        self.assertEqual(row['categoria'], 'Anuncios')
        self.assertEqual(row['fecha_publicacion'], '2026-12-02')
        self.assertEqual(row['url'], f'https://ayuntamientodeonzonilla.sedelectronica.es/preview-document/{doc}')

    def test_reads_all_pages_and_deduplicates(self):
        first_id = '9189beba-9e70-464c-812e-6b24a7fdae2b'
        second_id = 'b32222a0-9e24-4883-a187-b74e43321cbe'
        first = _page(_row(first_id, 'Aviso de tráfico'), '/next')
        second = ('<ajax-response>' + _row(second_id, 'Aprobación inicial del presupuesto') +
                  '</ajax-response>')
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board('https://ayuntamientodeonzonilla.sedelectronica.es/board/',
                            fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]['titulo'], 'Aprobación inicial del presupuesto')

    def test_adapter_delegates_to_shared_reader(self):
        adapter = OnzonillaAyuntamientoAdapter('onzonilla')
        self.assertEqual(adapter.base_url, 'https://ayuntamientodeonzonilla.sedelectronica.es')


if __name__ == '__main__':
    unittest.main()
