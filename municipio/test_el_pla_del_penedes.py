import unittest
from unittest.mock import Mock

from municipio.adapters.el_pla_del_penedes import ElPlaDelPenedesAdapter, parse_page


class BoardParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_date_and_source_class(self):
        rows = parse_page({'totalPages': 1, 'currentPage': 0, 'edictes': [{
            'id_edicte': '42', 'titol': 'Aprovació padró fiscal', 'descripcio': 'Padró municipal',
            'data_publicacio': '2026-03-02', 'data_retirada': '2026-03-20', 'tags': ['ACTIU'],
            'classificacions': [
                {'concepte': 'Procedència', 'categoria': 'Àrea de Presidència'},
                {'concepte': 'Tipus de documents', 'categoria': 'Publicació', 'subcategoria': 'Anunci'},
            ],
        }]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-03-02')
        self.assertEqual(rows[0]['categoria'], 'Tipus de documents / Publicació / Anunci')
        self.assertEqual(rows[0]['procedimiento'], 'Àrea de Presidència')
        self.assertTrue(rows[0]['url'].startswith('https://'))

    def test_reader_visits_all_pages_and_deduplicates(self):
        first = {'totalPages': 2, 'totalEdictes': 2, 'currentPage': 0, 'edictes': [
            {'id_edicte': '1', 'titol': 'Convocatòria de ple'}]}
        second = {'totalPages': 2, 'totalEdictes': 2, 'currentPage': 1, 'edictes': [
            {'id_edicte': '2', 'titol': 'Borsa de treball'}]}
        adapter = ElPlaDelPenedesAdapter('el-pla-del-penedes')
        response1, response2 = Mock(), Mock()
        response1.json.return_value = first; response2.json.return_value = second
        response1.raise_for_status.return_value = None; response2.raise_for_status.return_value = None
        adapter.session.get = Mock(side_effect=[response1, response2])
        result = adapter.read_anuncios('https://tauler.seu-e.cat/inici?idEns=816400000')
        self.assertEqual([x['documento_id'] for x in result.anuncios], ['1', '2'])
        self.assertEqual(adapter.session.get.call_count, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)


if __name__ == '__main__':
    unittest.main()
