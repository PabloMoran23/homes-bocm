import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://villardeolalla.sedelectronica.es/board/"


def row(doc, title):
    return (f'<tr><td class="class_name">{title}</td>'
            '<td class="class_folderCode">EXP-1</td>'
            '<td class="class_folderName">General</td>'
            '<td class="class_boardCategory">Anuncios</td>'
            '<td class="class_description">Descripción</td>'
            '<td class="class_dateFrom">02/12/2026</td>'
            '<td><a href="/board/preview-document/' + doc + '">Ver</a></td></tr>')


class GestionaCaptureTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '<table>' + row('00000000-0000-0000-0000-000000000001', 'Convocatoria de empleo público') + '</table>'
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice['titulo'], 'Convocatoria de empleo público')
        self.assertEqual(notice['categoria'], 'Anuncios')
        self.assertEqual(notice['fecha_publicacion'], '2026-12-02')

    def test_reads_more_than_one_page(self):
        more = '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/board/?wicket:interface=next\')">Mostrar más</a>'
        first = '<table>' + row('00000000-0000-0000-0000-000000000001', 'Aviso general') + '</table>' + more
        second = '<table>' + row('00000000-0000-0000-0000-000000000002', 'Bando municipal') + '</table>'
        calls = []
        def fetch(request: Request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second
        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({r['titulo'] for r in result.anuncios}, {'Aviso general', 'Bando municipal'})


if __name__ == '__main__':
    unittest.main()
