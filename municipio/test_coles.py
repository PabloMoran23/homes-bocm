import unittest
from unittest.mock import patch
from urllib.request import Request

from municipio.adapters.coles import ColesAyuntamientoAdapter
from municipio.gestiona_board import read_board

BOARD = 'https://concellodecoles.sedelectronica.gal/board/'


def row(doc, title, date='02/12/2026', category='Emprego Público'):
    return f'''<tr><td class="class_name"><a href="https://concellodecoles.sedelectronica.gal/preview-document/{doc}" title="{title}">{title}</a></td><td class="class_folderCode">1347/2026</td><td class="class_folderName">Seleccións de Persoal</td><td class="class_boardCategory">{category}</td><td class="class_description">{title} descrición</td><td class="class_dateFrom">{date}</td></tr>'''


def page(rows, more=''):
    return '<table class="AdvertisementBoardListPanel">' + ''.join(rows) + '</table>' + more


class ColesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        html = page([row('148d465b-4e8b-4cfb-aca5-f323f54e0dbe', 'Bases de selección', category='Emprego Público')])
        from municipio.gestiona_board import parse_rows
        results = parse_rows(html, BOARD)
        self.assertEqual(len(results), 1)
        rec = results[0]
        self.assertEqual(rec['categoria'], 'Emprego Público')
        self.assertEqual(rec['procedimiento'], 'Seleccións de Persoal')
        self.assertEqual(rec['fecha_publicacion'], '2026-12-02')
        self.assertEqual(rec['expediente'], '1347/2026')
        self.assertEqual(rec['url'], 'https://concellodecoles.sedelectronica.gal/preview-document/148d465b-4e8b-4cfb-aca5-f323f54e0dbe')

    def test_reads_more_than_one_page(self):
        next_call = "<a class=\"more_results\" onclick=\"wicketAjaxGet('/next', null)\">more</a>"
        first = page([row('148d465b-4e8b-4cfb-aca5-f323f54e0dbe', 'Bases')], next_call)
        second = page([row('317ff123-a9d8-4a3a-bd78-120df8c4b92a', 'Edicto', '01/12/2026', 'Anuncios')])
        calls = []
        def fetch(request: Request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second
        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({r['titulo'] for r in result.anuncios}, {'Bases', 'Edicto'})

    def test_adapter_uses_shared_reader(self):
        adapter = ColesAyuntamientoAdapter('coles')
        with patch('municipio.adapters.coles.read_board') as reader:
            adapter.read_anuncios(BOARD)
        reader.assert_called_once_with(BOARD, delay_s=0.4)


if __name__ == '__main__':
    unittest.main()
