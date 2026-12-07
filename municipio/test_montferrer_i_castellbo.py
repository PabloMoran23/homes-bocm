import unittest
from unittest.mock import patch
from municipio.adapters.montferrer_i_castellbo import parse_page, MontferrerICastellboAdapter

class Response:
    def __init__(self, data): self.data = data
    def raise_for_status(self): pass
    def json(self): return self.data

class Session:
    def __init__(self): self.calls = []
    def get(self, url, **kwargs):
        self.calls.append(url)
        if '/662350' in url: return Response({'documents': [], 'adjunts': [], 'referencias': []})
        if 'page=1' in url: return Response({'totalPages':2,'totalEdictes':2,'currentPage':1,'edictes':[{'id_edicte':'662359','titol':'Permuta','data_publicacio':'2026-12-04','classificacions':[]} ]})
        return Response({'totalPages':2,'totalEdictes':2,'currentPage':0,'edictes':[{'id_edicte':'662350','titol':'Aprovació inicial pressupost','descripcio':'Pressupost','data_publicacio':'04/12/2026','data_retirada':'28/12/2026','tags':['ACTIU'],'classificacions':[{'categoria':'Secretaria-intervenció'}]}]})

class AdapterTest(unittest.TestCase):
    def test_non_urbanism_notice_and_date_metadata(self):
        rows = parse_page({'edictes':[{'id_edicte':'7','titol':'Pressupost','data_publicacio':'04/12/2026','classificacions':[{'categoria':'Secretaria'}]}]}, 'https://tauler.seu-e.cat/inici?idEns=2514030008')
        self.assertEqual(rows[0]['categoria'], 'Secretaria')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-12-04')
        self.assertTrue(rows[0]['id'].startswith('etauler-montferrer-i-castellbo-'))
    def test_reader_visits_pages_and_unites(self):
        session = Session()
        with patch('municipio.adapters.montferrer_i_castellbo.requests.Session', return_value=session):
            result = MontferrerICastellboAdapter('montferrer-i-castellbo').read_anuncios('https://tauler.seu.cat/inici?idEns=2514030008')
        self.assertEqual([r['documento_id'] for r in result.anuncios], ['662350','662359'])
        self.assertFalse(result.truncated)
        self.assertTrue(any('page=1' in u for u in session.calls))

if __name__ == '__main__': unittest.main()
