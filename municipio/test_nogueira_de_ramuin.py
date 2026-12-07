import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.nogueira_de_ramuin import parse_planning_inventory


def _row(doc_id, title, category):
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td><td class="class_boardCategory">{category}</td>
    <td><a href="/preview-document/{doc_id}">ver</a></td></tr>'''


class NoticeBoardTests(unittest.TestCase):
    def test_reads_all_categories_across_more_pages(self):
        first = f'''<table>{_row('11111111-1111-4111-8111-111111111111', 'Bases de emprego', 'Emprego')}
        {_row('22222222-2222-4222-8222-222222222222', 'Aviso de tráfico', 'Avisos')}</table>
        <a class="more_results" href="#" onclick="wicketAjaxGet('/board/more?page=1')">Máis publicacións</a>'''
        second = f'''<table>{_row('33333333-3333-4333-8333-333333333333', 'Aprobación do plan', 'Urbanismo')}</table>'''
        replies = iter((first, second))
        requests = []

        def fetch(request):
            requests.append(request)
            return next(replies)

        result = read_board(
            'https://nogueiraderamuin.sedelectronica.es/board/',
            delay_s=0,
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row['categoria'] for row in result.anuncios], ['Emprego', 'Avisos', 'Urbanismo'])
        self.assertEqual(len({row['id'] for row in result.anuncios}), 3)

    def test_parses_verified_siotuga_plan_row(self):
        page = '''<table><tr><td>32052</td><td>Nogueira de Ramuín</td>
        <td>Plan xeral de ordenación municipal</td><td>2001-11-13</td>
        <td>Planeamento xeral non adaptado á LOUG</td><td></td></tr></table>'''
        [record] = parse_planning_inventory(page)
        self.assertEqual(record['codigo_ine'], '32052')
        self.assertEqual(record['fecha_aprob'], '2001-11-13')
        self.assertIsNone(record['lat'])
        self.assertFalse(record['publication_ready'])


if __name__ == '__main__':
    unittest.main()
