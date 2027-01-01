import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from municipio.adapters.nigran import (
    NigranAyuntamientoAdapter,
    parse_projects,
    parse_siotuga_inventory,
)


class TestNigran(unittest.TestCase):
    def test_current_link_not_forms(self):
        h = (
            '<a href="https://www.dropbox.com/new">Plan Xeral de Ordenación Municipal '
            '(Documento aprobado provisionalmente - 2026)</a><a href="/form">Solicitude</a>'
        )
        r = parse_projects(h)
        self.assertEqual(len(r), 1)
        self.assertIn('provisionalmente', r[0]['titulo'])
        self.assertIsNone(r[0]['fecha_aprob'])

    def test_siotuga_inventory_keeps_source_dates(self):
        rows = parse_siotuga_inventory({
            14: [{
                'id': '22887',
                'docnome': 'TEXTO REFUNDIDO',
                'figura': 'Normas Subsidiarias de Planeamento',
                'fechaaddef': '1991-05-16',
                'fechadog': None,
            }],
            13: [],
            16: [],
            18: [],
        })
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['fecha_aprob'], '1991-05-16')
        self.assertIsNone(rows[0]['fecha_publicacion'])
        self.assertEqual(rows[0]['source'], 'xunta_siotuga')
        self.assertEqual(rows[0]['codigo_ine'], '36035')

    def test_tls_failure_uses_siotuga(self):
        adapter = NigranAyuntamientoAdapter('nigran')
        fallback = parse_siotuga_inventory({
            14: [{
                'id': '22887',
                'docnome': 'TEXTO REFUNDIDO',
                'figura': 'Normas Subsidiarias de Planeamento',
                'fechaaddef': '1991-05-16',
            }],
        })
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'proyectos.jsonl'
            with patch.object(adapter, '_fetch_sede', side_effect=URLError('SSL: UNEXPECTED_EOF_WHILE_READING')), \
                 patch('municipio.adapters.nigran.fetch_siotuga_inventory', return_value=fallback):
                result = adapter.update_proyectos(out, Path(tmp) / 'state.json')
            written = [json.loads(line) for line in out.read_text(encoding='utf-8').splitlines() if line]
        self.assertEqual(result['rows'], 1)
        self.assertEqual(result['fallback'], 'municipal_tls')
        self.assertEqual(written[0]['documento_id'], '22887')

    def test_http_403_does_not_fallback(self):
        adapter = NigranAyuntamientoAdapter('nigran')
        err = HTTPError(SOURCE := 'https://nigran.sedelectronica.gal/info.0', 403, 'Forbidden', hdrs=None, fp=None)
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(adapter, '_fetch_sede', side_effect=err), \
                 patch('municipio.adapters.nigran.fetch_siotuga_inventory') as fetch:
                with self.assertRaises(HTTPError):
                    adapter.update_proyectos(Path(tmp) / 'proyectos.jsonl', Path(tmp) / 'state.json')
                fetch.assert_not_called()
