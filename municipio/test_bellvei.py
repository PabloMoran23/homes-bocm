import unittest
from urllib.request import Request

from municipio.adapters.bellvei import parse_project_page
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Selecció de personal</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Publicació oficial</td>'
        '<td class="class_dateFrom">04/12/2026</td>'
        '<td><a href="https://bellvei.eadministracio.cat/preview-document/' + doc_id + '">PDF</a></td></tr>'
    )


class BellveiBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_category(self):
        page = '<table>' + _row(
            '11111111-1111-4111-8111-111111111111',
            'Llistat d’admesos d’una borsa de treball',
            'Personal',
        ) + '</table>'
        result = read_board(
            'https://bellvei.eadministracio.cat/board/',
            fetch=lambda request: page,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice['titulo'], 'Llistat d’admesos d’una borsa de treball')
        self.assertEqual(notice['categoria'], 'Personal')
        self.assertEqual(notice['fecha_publicacion'], '2026-12-04')

    def test_reads_more_than_one_page_without_category_filtering(self):
        first = (
            '<table>' + _row('11111111-1111-4111-8111-111111111111', 'Convocatòria de personal', 'Personal')
            + '</table><a class="more_results" href="/board/more" onclick="wicketAjaxGet(\'/board/more\')">More</a>'
        )
        second = '<table>' + _row(
            '22222222-2222-4222-8222-222222222222', 'Aprovació d’una ordenança fiscal', 'Anuncis'
        ) + '</table>'
        requests = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(
            'https://bellvei.eadministracio.cat/board/',
            fetch=fake_fetch,
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {notice['categoria'] for notice in result.anuncios},
            {'Personal', 'Anuncis'},
        )

    def test_rpuc_parser_keeps_bellvei_planning_records_only(self):
        rows = parse_project_page({
            'llistat': [
                {'codi': '21890', 'municipi': 'Bellvei', 'instrumentca': 'Normes subsidiàries',
                 'tema': 'Revisió de les Normes', 'nomComplet': '2001 / 000772 / T'},
                {'codi': '236793', 'municipi': 'Tarragona', 'instrumentca': 'Pla territorial',
                 'tema': 'Pla territorial parcial', 'nomComplet': '2007 / 029254 / T'},
            ]
        })
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['rpuc_id'], '21890')
        self.assertEqual(rows[0]['codigo_ine'], '43024')


if __name__ == '__main__':
    unittest.main()
