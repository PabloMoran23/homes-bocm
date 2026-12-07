import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = 'https://guijodegalisteo.sedelectronica.es/board/'


def row(doc_id, title, date):
    return f'''<tr><td class="class_name"><a href="https://guijodegalisteo.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td><td class="class_folderCode">EXP-1</td><td class="class_folderName">Normativa</td><td class="class_boardCategory">Anuncios</td><td class="class_description">Detalle</td><td class="class_dateFrom">{date}</td></tr>'''


def page(rows, more=''):
    return '<table>' + rows + '</table>' + more


class GuijoDeGalisteoBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata(self):
        doc = 'd8e1bd82-40e2-456c-a8e8-c11fa8a8563a'
        records = parse_rows(page(row(doc, 'Anuncio de empleo público', '20/11/2026')), BOARD)
        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice['titulo'], 'Anuncio de empleo público')
        self.assertEqual(notice['fecha_publicacion'], '2026-11-20')
        self.assertEqual(notice['categoria'], 'Anuncios')
        self.assertEqual(notice['procedimiento'], 'Normativa')
        self.assertEqual(notice['url'], BOARD.replace('/board/', f'/preview-document/{doc}'))

    def test_reader_collects_multiple_pages_without_filtering(self):
        first = page(row('d8e1bd82-40e2-456c-a8e8-c11fa8a8563a', 'Aviso general', '01/02/2026'),
                     """<a class="more_results" href="#" onclick="wicketAjaxGet('/next',null)">Mostrar más</a>""")
        second = page(row('958ed0e0-3350-4ce0-9ee7-60cf0165a953', 'Convocatoria de empleo', '03/02/2026'))
        requested = []
        def fetch(req: Request):
            requested.append(req.full_url)
            return first if len(requested) == 1 else second
        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn('Convocatoria de empleo', [x['titulo'] for x in result.anuncios])


if __name__ == '__main__':
    unittest.main()
