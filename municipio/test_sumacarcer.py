import unittest
from unittest.mock import patch

from municipio.adapters.sumacarcer import SumacarcerAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://sumacarcer.sedelectronica.es/board/"
DOC1 = "11111111-1111-4111-8111-111111111111"
DOC2 = "22222222-2222-4222-8222-222222222222"


def row(doc_id, title, date):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">General</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">document</a></td></tr>'
    )


def page(contents, more=False):
    link = ('<div id="pager"><a class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'/board?x=2\')">Más</a></div>') if more else ''
    return '<table>' + contents + '</table>' + link


class SumacarcerAdapterTests(unittest.TestCase):
    def test_reads_all_categories_through_shared_board_reader(self):
        expected = object()
        with patch('municipio.adapters.sumacarcer.read_board', return_value=expected) as reader:
            adapter = SumacarcerAyuntamientoAdapter('sumacarcer', {'request_delay_s': 0})
            self.assertIs(adapter.read_anuncios(BOARD), expected)
            reader.assert_called_once_with(BOARD, delay_s=0.0, insecure_ssl=False)

    def test_shared_reader_collects_non_urbanism_notice_across_pages(self):
        responses = [
            page(row(DOC1, 'Edicte aprovació padró IAE', '02/07/2026'), more=True),
            page(row(DOC2, 'Anuncio IAE - cobranza', '01/07/2026')),
        ]
        requested = []

        def fetch(request):
            requested.append(request.full_url)
            return responses.pop(0)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requested), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row['titulo'] for row in result.anuncios}, {
            'Edicte aprovació padró IAE', 'Anuncio IAE - cobranza'
        })
        self.assertEqual({row['fecha_publicacion'] for row in result.anuncios}, {
            '2026-07-02', '2026-07-01'
        })
        self.assertFalse(result.truncated)


if __name__ == '__main__':
    unittest.main()
