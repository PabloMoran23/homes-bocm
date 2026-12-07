import unittest
from unittest.mock import patch

from municipio.adapters.alcarras import AlcarrasAyuntamientoAdapter, BOARD
from municipio.gestiona_board import read_board


def row(doc_id, title, procedure='Procediment Genèric', category='Anuncis', date='04/12/2026'):
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td><td class="class_folderCode">22/2026</td><td class="class_folderName">{procedure}</td><td class="class_boardCategory">{category}</td><td class="class_description">Publicació municipal</td><td class="class_dateFrom">{date}</td></tr>'''


def page(rows, more=''):
    return '<table>' + ''.join(rows) + '</table>' + more


class AlcarrasAdapterTests(unittest.TestCase):
    def test_reads_non_urbanism_notice(self):
        item = row('11111111-1111-1111-1111-111111111111', 'Aprovació d’ajut cultural', 'Subvencions', 'Subvencions')
        calls = []
        adapter = AlcarrasAyuntamientoAdapter('alcarras')
        with patch('municipio.adapters.alcarras.read_board', side_effect=lambda url, **kwargs: calls.append(url) or read_board(url, fetch=lambda req: page([item]), delay_s=0)):
            result = adapter.read_anuncios(BOARD)
        self.assertEqual(calls, [BOARD])
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]['titulo'], 'Aprovació d’ajut cultural')
        self.assertEqual(result.anuncios[0]['categoria'], 'Subvencions')

    def test_reads_multiple_pages(self):
        first = row('11111111-1111-1111-1111-111111111111', 'Aprovació d’ajut cultural', 'Subvencions', 'Subvencions')
        second = row('22222222-2222-2222-2222-222222222222', 'Aprovació inicial d’ordenança', 'Normativa', 'Anuncis', '03/12/2026')
        start = page([first], '<div id="pager"><a class="more_results" href="#" onclick="wicketAjaxGet(\'/more\')">Més</a></div>')
        ajax = '<ajax-response><component id="pager"><![CDATA[' + page([second]) + ']]></component></ajax-response>'
        calls = []
        def fetch(req):
            calls.append(req.full_url)
            return start if len(calls) == 1 else ajax
        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({r['titulo'] for r in result.anuncios}, {'Aprovació d’ajut cultural', 'Aprovació inicial d’ordenança'})


if __name__ == '__main__':
    unittest.main()
