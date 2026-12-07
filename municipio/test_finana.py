import unittest
from unittest.mock import patch

from municipio.adapters.finana import FinanaAyuntamientoAdapter
from municipio.gestiona_board import read_board


def row(title, docid):
    return (f'<tr><td class="class_name">{title}</td>'
            f'<td><a href="/preview-document/{docid}">documento</a></td></tr>')


class FinanaAdapterTests(unittest.TestCase):
    def test_non_urban_notice_is_retained(self):
        html = '<table>' + row('Corte de agua en el barrio', '11111111-1111-4111-8111-111111111111') + '</table>'
        from municipio.gestiona_board import parse_rows
        notices = parse_rows(html, 'https://sede.finana.es/board/')
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]['titulo'], 'Corte de agua en el barrio')

    def test_shared_reader_visits_second_page(self):
        first = ('<table>' + row('Aviso de horarios', '11111111-1111-4111-8111-111111111111') +
                 '</table><a class="more_results" wicketAjaxGet("/next")>Mostrar más</a>')
        second = '<ajax-response>' + row('Bando de fiestas', '22222222-2222-4222-8222-222222222222') + '</ajax-response>'
        pages = iter([first, second])
        result = read_board('https://sede.finana.es/board/', delay_s=0,
                            fetch=lambda request: next(pages), sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_archive_access_gap_marks_partial(self):
        current = type('Result', (), {'anuncios': [{'id': 'one'}], 'clicks': 0, 'truncated': False})()
        adapter = FinanaAyuntamientoAdapter('finana', {}, 'https://sede.finana.es')
        with patch('municipio.adapters.finana.read_board', return_value=current), patch(
                'requests.get', side_effect=OSError('denied')):
            result = adapter.read_anuncios('https://sede.finana.es/board/')
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == '__main__':
    unittest.main()
