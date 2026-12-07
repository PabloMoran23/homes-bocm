import unittest
from unittest.mock import Mock

from municipio.adapters.el_morell import BOARD, ElMorellAyuntamientoAdapter


def record(doc_id, title, category='Anunci'):
    return {'id_edicte': str(doc_id), 'titol': title, 'descripcio': title,
            'data_publicacio': '2026-03-04', 'data_retirada': '2026-03-20',
            'classificacions': [{'categoria': category, 'subcategoria': None}], 'tags': ['ACTIU']}


class ElMorellBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {'totalPages': 1, 'totalEdictes': 1,
                                      'edictes': [record('1', 'Borsa de treball de peons')]}
        result = ElMorellAyuntamientoAdapter._read_anuncios(BOARD, get=lambda *a, **k: response)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]['titulo'], 'Borsa de treball de peons')
        self.assertEqual(result.anuncios[0]['categoria'], 'Anunci')
        self.assertEqual(result.anuncios[0]['fecha_publicacion'], '2026-03-04')
        self.assertFalse(result.truncated)

    def test_reads_all_pages_and_deduplicates(self):
        payloads = [
            {'totalPages': 2, 'totalEdictes': 2, 'edictes': [record('1', 'Oferta de treball')]},
            {'totalPages': 2, 'totalEdictes': 2, 'edictes': [record('1', 'Oferta de treball'), record('2', 'Ordenança fiscal')]},
        ]
        calls = []
        def get(url, **kwargs):
            calls.append(url)
            response = Mock()
            response.raise_for_status.return_value = None
            response.json.return_value = payloads[len(calls)-1]
            return response
        result = ElMorellAyuntamientoAdapter._read_anuncios(BOARD, get=get)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == '__main__':
    unittest.main()
