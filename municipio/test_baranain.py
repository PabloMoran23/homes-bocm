import io
import json
import unittest
import urllib.error
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from municipio.adapters.baranain import BaranainAyuntamientoAdapter, parse_idena_feature, parse_projects
from municipio.onboarding_snapshot import reviewed_records

def feature(muni='Barañáin / Barañain', code=901, instrument='Plan General de Ordenación Urbana',
            url='https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html#/instrumento/2040'):
    return {'properties': {'CMUNICIPIO': code, 'MUNICIPIO': muni, 'INSTRUMENT': instrument, 'URLSIUN': url, 'URLBON': ''}}

class Response:
    def __init__(self, payload, headers=None):
        self.payload = payload
        self.headers = headers or {}
    def read(self, limit=-1):
        return self.payload if limit < 0 else self.payload[:limit]
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False

class BaranainTests(unittest.TestCase):
    def test_participation_is_not_approval_or_recruitment(self):
        def r(n,t):return {'id':n,'title':{'rendered':t},'link':'https://www.baranain.es/post/','date':'2024-01-01'}
        rows=parse_projects([r(1,'Plan de Participación del Plan Especial de Actuación Urbana parcela E1'),r(2,'Concurso traslado especial')])
        self.assertEqual(len(rows),1)
        self.assertIsNone(rows[0]['fecha_aprob'])

    def test_idena_keeps_only_baranain_plan_general(self):
        row = parse_idena_feature(feature())
        self.assertEqual(row['expediente'], '2040')
        self.assertEqual(row['source'], 'navarra_idena')
        self.assertEqual(len(reviewed_records(Path('proyectos.jsonl'), [row])), 1)
        self.assertIsNone(parse_idena_feature(feature(muni='Orbara', code=196)))
        self.assertIsNone(parse_idena_feature(feature(instrument='Normas Subsidiarias')))
        self.assertIsNone(parse_idena_feature(feature(url='http://example.test/instrumento/2040')))

    def test_wordpress_timeout_reads_idena(self):
        body = json.dumps({'features': [feature()]}).encode()
        def fake(req, timeout=25):
            if 'baranain.es' in req.full_url:
                raise urllib.error.URLError(TimeoutError('timed out'))
            return Response(body)
        with TemporaryDirectory() as tmp, patch('municipio.adapters.baranain.urlopen', fake):
            result = BaranainAyuntamientoAdapter('baranain').backfill_proyectos(Path(tmp)/'proyectos.jsonl')
            written = (Path(tmp)/'proyectos.jsonl').read_text()
        self.assertEqual(result['rows'], 1)
        self.assertIn('idena.navarra.es', result['source'])
        self.assertIn('idena_plan_municipal', written)

    def test_wordpress_http_error_is_not_replaced(self):
        def fake(req, timeout=25):
            raise urllib.error.HTTPError(req.full_url, 404, 'Not Found', hdrs=None, fp=io.BytesIO(b''))
        with TemporaryDirectory() as tmp, patch('municipio.adapters.baranain.urlopen', fake):
            with self.assertRaises(urllib.error.HTTPError):
                BaranainAyuntamientoAdapter('baranain').backfill_proyectos(Path(tmp)/'proyectos.jsonl')
