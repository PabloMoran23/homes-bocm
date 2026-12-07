import unittest

from municipio.gestiona_board import read_board


def row(doc_id, title, procedure, category):
    return (f'<tr><td class="class_name">{title}</td>'
            f'<td class="class_folderCode">{doc_id}</td>'
            f'<td class="class_folderName">{procedure}</td>'
            f'<td class="class_boardCategory">{category}</td>'
            f'<td class="class_description">Aviso público</td>'
            f'<td class="class_dateFrom">06/12/2026</td>'
            f'<td><a href="https://ayuntamientodefasnia.sedelectronica.es/preview-document/{doc_id}">ver</a></td></tr>')


def page(record, more=''):
    return '<table>' + record + '</table>' + more


class FasniaBoardTests(unittest.TestCase):
    def test_paginates_and_keeps_non_urbanism_notices(self):
        board = 'https://ayuntamientodefasnia.sedelectronica.es/board/'
        first = page(row('a', 'Convocatoria Juez de Paz', 'Juzgado de Paz', 'Anuncios'),
                     '<a class="more_results" id="more" href="#" onclick="wicketAjaxGet(\'/next\')">Más</a>')
        second = page(row('b', 'Aprobación de presupuesto', 'Presupuesto', 'Anuncios'))
        responses = [first, second]

        def fake_fetch(request):
            return responses.pop(0)

        result = read_board(board, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]['procedimiento'], 'Juzgado de Paz')
        self.assertEqual(result.anuncios[0]['fecha_publicacion'], '2026-12-06')
        self.assertTrue(result.anuncios[0]['url'].startswith('https://'))


if __name__ == '__main__':
    unittest.main()
