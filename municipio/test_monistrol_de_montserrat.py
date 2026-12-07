import unittest
import json
from io import BytesIO
from unittest.mock import patch
from municipio.adapters.monistrol_de_montserrat import parse_page
from municipio.adapters.monistrol_de_montserrat import MonistrolDeMontserratAdapter

class MonistrolParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserved(self):
        data={'edictes':[{'id_edicte':123,'titol':'Convocatòria de personal','descripcio':'Places d’auxiliar','data_publicacio':'2026-03-04T10:00:00Z','classificacions':[{'categoria':'Ocupació'}],'expedient':'RH-4'}]}
        row=parse_page(data,'https://tauler.seu.cat/inici.do?idens=812710007')[0]
        self.assertEqual(row['titulo'],'Convocatòria de personal'); self.assertEqual(row['fecha_publicacion'],'2026-03-04'); self.assertEqual(row['categoria'],[{'categoria':'Ocupació'}])
    def test_multiple_pages_are_parsed(self):
        first={'edictes':[{'id_edicte':'a','titol':'Ordenança','data_publicacio':'2026-01-01'}],'totalPages':2}
        second={'edictes':[{'id_edicte':'b','titol':'Licitació'}],'totalPages':2}
        self.assertEqual([r['documento_id'] for r in parse_page(first,'https://tauler.seu.cat/inici.do?idens=812710007')+parse_page(second,'https://tauler.seu.cat/inici.do?idens=812710007')],['a','b'])

    def test_reader_visits_each_page_of_active_and_archive_lists(self):
        calls=[]
        def fake_open(request, timeout=30):
            from urllib.parse import parse_qs, urlparse
            query=parse_qs(urlparse(request.full_url).query)
            body=json.loads(request.data)
            state=body['state']; page=int(query['page'][0]); calls.append((state,page))
            count=2 if state=='1' else 3
            data={'totalPages':count,'edictes':[{'id_edicte':f'{state}-{page}','titol':'Avis municipal'}]}
            return BytesIO(json.dumps(data).encode())
        with patch('municipio.adapters.monistrol_de_montserrat.urlopen',fake_open):
            result=MonistrolDeMontserratAdapter('monistrol-de-montserrat').read_anuncios('https://tauler.seu.cat/inici.do?idens=812710007')
        self.assertEqual(calls,[('1',0),('1',1),('2',0),('2',1),('2',2)])
        self.assertEqual(len(result.anuncios),5)
        self.assertFalse(result.truncated)
