import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board

BOARD = 'https://piles.sedelectronica.es/board/'


def row(doc_id, title, expediente):
    return f'''<tr><td class="class_name"><a href="https://piles.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td><td class="class_folderCode">{expediente}</td><td class="class_folderName">Procedimiento</td><td class="class_boardCategory">Categoria original</td><td class="class_description">Descripción</td><td class="class_dateFrom">01/02/2026</td></tr>'''


class PilesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_stable_source_id(self):
        page = '<table>' + row('11111111-1111-4111-8111-111111111111', 'Bolsa de empleo', '12/2026') + '</table>'
        from municipio.gestiona_board import parse_rows
        first = parse_rows(page, BOARD)[0]
        second = parse_rows(page, BOARD)[0]
        self.assertEqual(first['id'], second['id'])
        self.assertEqual(first['fuente'], 'gestiona')
        self.assertIn('/preview-document/', first['url'])
        self.assertEqual(first['titulo'], 'Bolsa de empleo')
        self.assertEqual(first['expediente'], '12/2026')
        self.assertEqual(first['categoria'], 'Categoria original')
        self.assertEqual(first['fecha_publicacion'], '2026-02-01')

    def test_reader_collects_second_page(self):
        first = '<table>' + row('11111111-1111-4111-8111-111111111111', 'Bolsa de empleo', '12/2026') + '</table><a class="more_results" id="pager" href="#" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        second = row('22222222-2222-4222-8222-222222222222', 'Aviso de horario', '13/2026') + '<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        requests = []
        def fetch(request: Request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second
        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({r['titulo'] for r in result.anuncios}, {'Bolsa de empleo', 'Aviso de horario'})


if __name__ == '__main__':
    unittest.main()
