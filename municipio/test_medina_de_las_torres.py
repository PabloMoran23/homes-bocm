import unittest

from municipio.adapters.medina_de_las_torres import collect_news, parse_board


class MedinaAdapterTests(unittest.TestCase):
    def test_board_keeps_non_urbanism_notice_and_original_category_dates(self):
        html = '''<table><tr><th>headers</th></tr><tr><td>2026</td><td>1</td><td>Empleo público</td><td><a href="/portal/tablonVirtual.do?expId=123">Convocatoria de empleo</a></td><td>02/01/2026</td><td>03/01/2026</td><td>Publicado</td></tr></table>'''
        rows = parse_board(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['categoria'], 'Empleo público')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-01-03')
        self.assertEqual(rows[0]['expediente'], '2026/1')

    def test_notice_archive_pagination(self):
        pages = {
            'https://example.test/board/': '<article><h2><a href="/a">Aviso general</a></h2></article><a class="next" href="/board/page/2">Siguiente</a>',
            'https://example.test/board/page/2': '<article><h2><a href="/b">Otro aviso</a></h2></article>'}
        rows, visited, truncated = collect_news('https://example.test/board/', pages.__getitem__)
        self.assertEqual(visited, 2)
        self.assertFalse(truncated)
        self.assertEqual({r['titulo'] for r in rows}, {'Aviso general', 'Otro aviso'})


if __name__ == '__main__':
    unittest.main()
