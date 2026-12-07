import unittest
from unittest.mock import patch
from municipio.adapters.les_preses import BOARD, LesPresesAyuntamientoAdapter

class LesPresesTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_official_metadata(self):
        payload = {'edictes': [{'id_edicte': '1713900000_123', 'titol': 'Aprovació inicial del pressupost',
            'data_publicacio': '2026-02-03', 'data_retirada': '2026-03-01',
            'classificacions': [{'categoria': 'Recursos Econòmics', 'subcategoria': 'Pressupost'}]}]}
        rows, pages = LesPresesAyuntamientoAdapter.parse_page(payload, BOARD)
        self.assertEqual(pages, 1)
        self.assertEqual(rows[0]['categoria'], 'Recursos Econòmics / Pressupost')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-02-03')
        self.assertIn('1713900000_123', rows[0]['url'])

    def test_pagination_collects_all_pages(self):
        class Response:
            status_code = 200
            def __init__(self, value): self.value = value
            def raise_for_status(self): pass
            def json(self): return self.value
        class Session:
            def get(self, *a, **k): return Response({})
            def post(self, url, params, **kwargs):
                page = params['page']
                return Response({'totalEdictes': 26, 'totalPages': 2, 'edictes': [
                    {'id_edicte': f'id-{page}', 'titol': f'Notice {page}'}]})
        adapter = LesPresesAyuntamientoAdapter('les-preses')
        with patch('municipio.adapters.les_preses.requests.Session', return_value=Session()):
            result = adapter.read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)

if __name__ == '__main__': unittest.main()
