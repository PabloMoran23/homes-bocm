import unittest
from urllib.parse import urlparse

from municipio.adapters.ribadedeva import LEGACY_BOARD, parse_legacy_page
from municipio.gestiona_board import read_board


class RibadedevaParserTests(unittest.TestCase):
    def test_legacy_includes_non_urbanism_employment_notice(self):
        page = '''<h3>01.-Formación y Empleo</h3><table id="tabla721"><tr><th>Título</th><th>Fecha Publicación</th><th>Fin</th></tr>
        <tr><td>Bolsa de empleo de Auxiliar Administrativo</td><td>29/06/2019</td><td></td><td><a href="/informacionpublica/infopublica_ver.action?id=65184">Mostrar</a></td></tr></table>'''
        # Legacy markup places the link in a fourth cell; all published categories
        # are retained without filtering by subject.
        got = parse_legacy_page(page, LEGACY_BOARD)
        self.assertEqual(len(got), 1)
        row = got[0]
        self.assertEqual(row['titulo'], 'Bolsa de empleo de Auxiliar Administrativo')
        self.assertEqual(row['fecha_publicacion'], '2019-06-29')
        self.assertEqual(row['documento_id'], '65184')
        self.assertTrue(row['url'].startswith('https://'))

    def test_gestiona_reader_follows_multiple_pages(self):
        board = 'https://ribadedeva.sedelectronica.es/board/'
        first = '''<div id="results"><table><tr><td class="class_name">Anuncio deportivo</td><td class="class_description">Bases de torneo</td></tr></table></div>
        <a id="pager" class="more_results" onclick="wicketAjaxGet('/next1')">Mostrar más</a>'''
        second_row = '''<tr><td class="class_name">Aprobación inicial del presupuesto</td><td class="class_folderCode">EXP-2</td></tr>'''
        last = ('<ajax-response><component id="results"><![CDATA[' + second_row +
                ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>')
        seen = []
        def fetch(request):
            seen.append(request.full_url)
            if len(seen) == 1:
                return first
            return last
        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(urlparse(seen[0]).netloc, 'ribadedeva.sedelectronica.es')
        self.assertIn('next1', seen[1])
        self.assertEqual({row['titulo'] for row in result.anuncios},
                         {'Anuncio deportivo', 'Aprobación inicial del presupuesto'})


if __name__ == '__main__':
    unittest.main()
