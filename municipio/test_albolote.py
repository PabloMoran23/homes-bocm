import unittest
from municipio.adapters.albolote import parse_projects, posts_from_search_html, search_page_count
class AlboloteTests(unittest.TestCase):
    def test_excludes_theatre_keeps_physical_works(self):
        def row(n,title):return {'id':n,'title':{'rendered':title},'link':'https://albolote.org/x/','date':'2026-01-02T10:00:00'}
        rows=parse_projects([row(1,'Obra teatral'),row(2,'Comienzan obras de reforma del puente')])
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['fecha_publicacion'],'2026-01-02')
        self.assertIsNone(rows[0]['fecha_aprob'])

    def test_search_html_keeps_the_same_works(self):
        html = '''
        <article id="post-9"><h2><a href="https://albolote.org/teatro/">Obra teatral</a>
        <time datetime="2026-01-02">2 enero, 2026</time></article>
        <article id="post-2"><h2><a href="https://albolote.org/puente/">Comienzan obras de reforma del puente</a>
        <p>Corte del puente.</p>
        <time datetime="2026-01-02">2 enero, 2026</time></article>
        <a href="https://albolote.org/page/3/?s=obras">3</a>
        '''
        self.assertEqual(search_page_count(html), 3)
        rows = parse_projects(posts_from_search_html(html))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-01-02')
        self.assertEqual(rows[0]['url'], 'https://albolote.org/puente/')
        self.assertIn('puente', rows[0]['descripcion'])
