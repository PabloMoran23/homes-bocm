import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id, title):
    return (f'<tr><td class="class_name">{title}</td>'
            f'<td class="class_folderCode">EXP-1</td>'
            f'<td class="class_dateFrom">01/02/2026</td>'
            f'<td><a href="/preview-document/{doc_id}">ver</a></td></tr>')


class AlmendralBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        rows = parse_rows('<table>' + _row('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'Convocatoria de empleo público') + '</table>', 'https://almendral.sedelectronica.es/board/')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Convocatoria de empleo público')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-02-01')
        self.assertEqual(rows[0]['url'], 'https://almendral.sedelectronica.es/preview-document/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa')

    def test_pagination_collects_all_rows(self):
        first = ('<table>' + _row('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'Anuncio uno') + '</table>'
                 '<a class="more_results" onclick="wicketAjaxGet(\'/ajax?page=2\')">Más</a>')
        second = '<ajax-response>' + _row('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', 'Anuncio dos') + '</ajax-response>'
        replies = iter((first, second))
        requests = []

        def fetch(request: Request):
            requests.append(request)
            return next(replies)

        result = read_board('https://almendral.sedelectronica.es/board/', fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(requests), 2)


if __name__ == '__main__':
    unittest.main()
