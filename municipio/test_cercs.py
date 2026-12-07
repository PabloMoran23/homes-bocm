import unittest
from unittest.mock import patch

from municipio.adapters.cercs import BOARD, CercsAyuntamientoAdapter, parse_board_page


class CercsBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved_with_date_and_description(self):
        html = '''<li class="article-item"><div class="tplDefault">
          <a href="https://www.cercs.cat/ajuntament/tauler-danuncis/ajuts.html"><p class="subtitle">AJUTS A FAMÍLIES</p></a>
          <div class="date">25/09/2026</div><div class="entradeta"><p>EXPDT.2026/1194 ajuts municipals</p></div>
        </div></li>'''
        rows, next_page = parse_board_page(html)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'AJUTS A FAMÍLIES')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-09-25')
        self.assertIn('EXPDT.2026/1194', rows[0]['descripcion'])

    def test_reader_visits_multiple_pages_and_deduplicates(self):
        first = '''<li class="article-item"><a href="/ajuntament/tauler-danuncis/a.html">Normativa A</a></li>
        <a href="?page=2">Següent</a>'''
        second = '''<li class="article-item"><a href="/ajuntament/tauler-danuncis/b.html">Ajut B</a></li>'''
        class Response:
            class Headers:
                def get_content_charset(self): return 'utf-8'
            headers = Headers()
            def __init__(self, value): self.value = value
            def read(self, n): return self.value.encode()
            def __enter__(self): return self
            def __exit__(self, *args): pass
        def fake_open(req, timeout=30):
            url = req.full_url
            if 'tauler.seu' in url:
                return Response('<html><div id="root"></div></html>')
            return Response(first if 'page=2' not in url else second)
        with patch('municipio.adapters.cercs.urlopen', side_effect=fake_open):
            result = CercsAyuntamientoAdapter().read_anuncios(BOARD)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(result.truncated)  # public e-Tauler mirror is a JS shell

    def test_project_record_is_deterministic(self):
        one = CercsAyuntamientoAdapter.parse_projects('<html></html>')
        two = CercsAyuntamientoAdapter.parse_projects('<html></html>')
        self.assertEqual(one, two)
        self.assertEqual(one[0]['codigo_ine'], '08268')
        self.assertIsNone(one[0]['fecha'])


if __name__ == '__main__':
    unittest.main()
