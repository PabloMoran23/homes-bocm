"""Deterministic tests for Belchite's shared Gestiona announcement capture."""
import unittest

from municipio.gestiona_board import read_board


BOARD = "https://belchite.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td><td><a href="/preview-document/{doc_id}">documento</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_boardCategory">{category}</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class BelchiteBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_category(self):
        first = f'''<table><tbody>{row('11111111-1111-4111-8111-111111111111', 'Aviso de agua', 'Bandos', '04/12/2026')}</tbody></table>'''
        result = read_board(BOARD, fetch=lambda request: first, sleep=lambda _: None)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]['titulo'], 'Aviso de agua')
        self.assertEqual(result.anuncios[0]['categoria'], 'Bandos')
        self.assertEqual(result.anuncios[0]['fecha_publicacion'], '2026-12-04')
        self.assertEqual(result.anuncios[0]['url'], 'https://belchite.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111')

    def test_follows_all_pages_and_deduplicates_rows(self):
        one = '''<div id="pager"><table><tbody>'''+row('11111111-1111-4111-8111-111111111111', 'Aviso de agua', 'Bandos', '04/12/2026')+'''</tbody></table>
        <a class="more_results" href="#" onclick="wicketAjaxGet('/page/2')">Mostrar más</a></div>'''
        two = '''<div id="pager"><table><tbody>'''+row('22222222-2222-4222-8222-222222222222', 'Convocatoria de empleo', 'Empleo', '03/12/2026')+'''</tbody></table>
        <a class="more_results" href="#" onclick="wicketAjaxGet('/page/3')">Mostrar más</a></div>'''
        three = '''<ajax-response><component id="rows"><![CDATA['''+row('33333333-3333-4333-8333-333333333333', 'Anuncio de obras', 'Urbanismo', '02/12/2026')+''']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'''
        responses = iter((one, two, three))
        result = read_board(BOARD, fetch=lambda request: next(responses), sleep=lambda _: None)

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual([item['titulo'] for item in result.anuncios], [
            'Aviso de agua', 'Convocatoria de empleo', 'Anuncio de obras',
        ])
        self.assertEqual(len({item['id'] for item in result.anuncios}), 3)


if __name__ == '__main__':
    unittest.main()
