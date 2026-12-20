import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import requests
from municipio.adapters.burlada import BurladaAyuntamientoAdapter as A
from municipio.onboarding_snapshot import reviewed_records

class BurladaTests(unittest.TestCase):
    def test_only_initial_notice_and_actual_publication_date(self):
        p={'id':12,'date':'2025-02-03T12:01:00','link':'https://www.burlada.es/noticias/peau/',
           'title':{'rendered':'Plan Especial de Actuación Urbana parcela 86'},
           'content':{'rendered':'Se inicia el proceso de participación. <a href="/plan.pdf">Plan</a>'}}
        rows=A.parse_posts([p]);self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['fecha_publicacion'],'2025-02-03');self.assertNotIn('lat',rows[0])
        p['content']['rendered']='Reunión de retorno <a href="/plan.pdf">Plan</a>'
        self.assertEqual(A.parse_posts([p]),[])
    def test_generic_title_uses_actual_body_heading(self):
        p={'id':15,'date':'2026-06-23T14:36:32','link':'https://www.burlada.es/noticias/peau/',
           'title':{'rendered':'¡Infórmate y participa!'},
           'content':{'rendered':'<h2>Plan especial Landazábal</h2>Se inicia el proceso de participación <a href="/p.pdf">Plan</a>'}}
        self.assertEqual(A.parse_posts([p])[0]['titulo'],'Plan especial Landazábal')

    def test_idena_keeps_only_burlada_plan_general(self):
        row = A.parse_idena_feature(self.feature())
        self.assertEqual(row['expediente'], '19357')
        self.assertEqual(row['source'], 'navarra_idena')
        self.assertIsNone(row['fecha'])
        self.assertEqual(len(reviewed_records(Path('proyectos.jsonl'), [row])), 1)
        self.assertIsNone(A.parse_idena_feature(self.feature(muni='Orbara', code=196)))
        self.assertIsNone(A.parse_idena_feature(self.feature(instrument='Normas Subsidiarias')))
        self.assertIsNone(A.parse_idena_feature(self.feature(url='http://example.test/instrumento/19357')))

    def test_wordpress_timeout_reads_idena(self):
        def fake(url, params=None, headers=None, timeout=25):
            if 'burlada.es' in url:
                raise requests.ConnectTimeout('timed out')
            return JsonResponse({'features': [self.feature()]})
        with TemporaryDirectory() as tmp, patch('municipio.adapters.burlada.requests.get', fake):
            result = A('burlada').backfill_proyectos(Path(tmp)/'proyectos.jsonl')
            written = (Path(tmp)/'proyectos.jsonl').read_text()
        self.assertEqual(result['rows'], 1)
        self.assertIn('idena.navarra.es', result['source'])
        self.assertIn('idena_plan_municipal', written)

    def test_wordpress_http_error_is_not_replaced(self):
        def fake(url, params=None, headers=None, timeout=25):
            return JsonResponse([], status=404, url=url)
        with TemporaryDirectory() as tmp, patch('municipio.adapters.burlada.requests.get', fake):
            with self.assertRaises(requests.HTTPError):
                A('burlada').backfill_proyectos(Path(tmp)/'proyectos.jsonl')

    @staticmethod
    def feature(muni='Burlada / Burlata', code=60, instrument='Plan General Municipal',
                url='https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html#/instrumento/19357'):
        return {'properties': {'CMUNICIPIO': code, 'MUNICIPIO': muni, 'INSTRUMENT': instrument,
                                'URLSIUN': url, 'URLBON': 'https://bon.navarra.es/es/anuncio/-/texto/2019/148/3/'}}

class JsonResponse:
    def __init__(self, payload, status=200, url='https://idena.navarra.es/ogc/wfs'):
        self.status_code = status
        self._payload = payload
        self.content = json.dumps(payload).encode()
        self.headers = {'X-WP-TotalPages': '1'}
        self.url = url
    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f'{self.status_code} for {self.url}')
    def json(self):
        return self._payload

if __name__=='__main__': unittest.main()
