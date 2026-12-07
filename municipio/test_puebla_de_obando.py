import unittest
from unittest.mock import patch

from municipio.gestiona_board import BoardResult
from municipio.adapters.puebla_de_obando import PueblaDeObandoAyuntamientoAdapter, parse_archive_page


PAGE_1 = '''<ul class="link-list">
<li><a href="ver.php?pag=163" title="PLAN DE EMPLEO SOCIAL 2018/2019. 17-10-2018"><span class="opacity-25">17-10-2018</span><p></p><span style="font-weight:normal">PLAN DE EMPLEO SOCIAL 2018/2019</span></a></li>
<li><a href="ver.php?pag=160" title="PLAN GENERAL MUNICIPAL. 25-09-2018"><span class="opacity-25">25-09-2018</span><p></p><span style="font-weight:normal">PLAN GENERAL MUNICIPAL DE PUEBLA DE OBANDO</span></a></li>
</ul><a title="Ir a la página 2" href="/tablon.php?ini=10">2</a>'''
PAGE_2 = '''<ul class="link-list"><li><a href="ver.php?pag=158" title="ORDENANZA. 12-09-2018"><span class="opacity-25">12-09-2018</span><p></p><span style="font-weight:normal">APROBACIÓN INICIAL DE ORDENANZA</span></a></li></ul><a title="Ir a la página 1" href="/tablon.php?ini=0">1</a>'''


class TestPueblaDeObando(unittest.TestCase):
    def test_archive_includes_non_urban_notice_and_explicit_date(self):
        rows, links = parse_archive_page('https://www.puebladeobando.es/tablon.php?ini=0', PAGE_1)
        employment = next(row for row in rows if row['documento_id'] == '163')
        self.assertIn('EMPLEO', employment['titulo'])
        self.assertEqual('2018-10-17', employment['fecha_publicacion'])
        self.assertTrue(links)

    def test_read_anuncios_visits_multiple_archive_pages_and_unions_board(self):
        class Response:
            def __init__(self, text, url): self.text, self.url = text, url
            def raise_for_status(self): pass
        def get(url, **kwargs):
            return Response(PAGE_1 if 'ini=0' in url else PAGE_2, url)
        adapter = PueblaDeObandoAyuntamientoAdapter('puebla-de-obando', {})
        base = BoardResult('https://puebladeobando.sedelectronica.es/board/',
                           [{'id': 'board-1', 'titulo': 'Aviso de cobranza'}], 0, False)
        with patch('municipio.adapters.puebla_de_obando.read_board', return_value=base), \
             patch('municipio.adapters.puebla_de_obando.requests.get', side_effect=get):
            result = adapter.read_anuncios(base.board_url)
        self.assertEqual(2, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual(4, len(result.anuncios))
        self.assertTrue(any(row['id'] == 'board-1' for row in result.anuncios))
        self.assertTrue(any('ORDENANZA' in row['titulo'] for row in result.anuncios))


if __name__ == '__main__':
    unittest.main()
