from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://lalqueriadelacomtessa.sedelectronica.es/board/"


def _row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name">{title}<a href="/board/preview-document/{doc_id}">ver</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Detalle</td>
    <td class="class_dateFrom">01/02/2025</td></tr>'''


def _more(page: int) -> str:
    return f'''<a class="more_results" id="more{page}" href="#" onclick="wicketAjaxGet('/board/?wicket:interface=:1:{page}'); return false">Mostrar más</a>'''


class GestionaCaptureTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urban_notice(self):
        first = '<table>' + _row('11111111-1111-1111-1111-111111111111', 'Aviso de horario') + '</table>' + _more(1)
        second = '<table>' + _row('22222222-2222-2222-2222-222222222222', 'Aprobación de ordenanza') + '</table>'
        responses = iter((first, '<ajax-response><component id="more1"><![CDATA[' + second + ']]></component></ajax-response>'))
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x['titulo'] for x in result.anuncios], ['Aviso de horario ver', 'Aprobación de ordenanza ver'])
        self.assertEqual(result.anuncios[0]['fecha_publicacion'], '2025-02-01')
        self.assertTrue(all(x['id'].startswith('gestiona-') for x in result.anuncios))


if __name__ == '__main__':
    unittest.main()
