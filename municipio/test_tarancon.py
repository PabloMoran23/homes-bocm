import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import requests

from municipio.adapters.tarancon import (
    ARCHIVE,
    TaranconAyuntamientoAdapter,
    parse_inventory,
    parse_jccm_archive,
    parse_jccm_inventory,
)
from municipio.manifest import load_manifest, load_yaml


MP = 'Modificaciones Puntuales a las Normas Subsidiarias'
ED = 'Estudios de Detalle'


def page(body):
    return '<main id="content">8.3. NORMATIVA URBANÍSTICA' + body + '</main>'


def doc(identifier, title, description=''):
    return f'<a href="https://tarancon.sedelectronica.es/preview-document/{identifier}" title="{description}">{title}</a>'


def fixtures():
    folders = ''.join(f'''<a class="exp" onclick="wicketAjaxGet('../../?x=public')">{name} ( {count} )</a>'''
                      for name, count in [(MP, 1), (ED, 3)])
    root = page(folders + doc('a', 'Tomo I: NORMAS SUBSIDIARIAS DE TARANCÓN')
                + doc('b', 'Tomo II: NORMAS SUBSIDIARIAS DE TARANCÓN')
                + doc('c', 'Tomo III: NORMAS SUBSIDIARIAS DE TARANCÓN')
                + doc('guide', 'GUÍA DEL PATRIMONIO HISTÓRICO-ARTÍSTICO DE TARANCÓN (04/1995)'))
    pages = {MP: page(doc('mp', 'URB MP Nº 28 OR-10 BOP 20250806')),
             ED: page(doc('ed1', 'URB ED MANZANA NORIA memoria')
                      + doc('ed2', 'URB ED MANZANA NORIA planos')
                      + doc('ed3', 'URB ED MANZANA NORIA DOCM 20231027',
                            'Acuerdo del Pleno, de fecha 11/10/2023, por el que se aprueba definitivamente expediente de estudio de detalle.'))}
    return root, pages


def jccm_inventory():
    return {'features': [{'attributes': {
        'COD_INE': '16203', 'COD_PROV': '16', 'MUNICIPIO': 'Tarancón',
        'PLAN_': 'NNSS-B', 'NOM_PLAN': 'Normas Subsidiarias tipo b',
        'DISPONIBLE': 'SI', 'DESCARGA': ARCHIVE,
        'FECHA_APRO': 925776000000, 'FECHA_ACTU': 1710115200000,
    }}]}


def jccm_archive(extra=None):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        archive.writestr(
            '16203_TARANCON/1_Plan General_NNSS-B 1999/2_Modificaciones puntuales/'
            '17-02-203 NN SS 26/diligencia.pdf',
            b'%PDF-1.4 fixture',
        )
        archive.writestr(
            '16203_TARANCON/2_Otros Planes/ED_Estudios de Detalle/'
            'AAAA-MM-DD ED NOMBRE/plantilla.pdf',
            b'%PDF-1.4 template',
        )
        if extra:
            archive.writestr(extra, b'not a pdf')
    return stream.getvalue()


class TaranconTests(unittest.TestCase):
    def test_grouping_and_date_provenance(self):
        rows = parse_inventory(*fixtures())
        self.assertEqual(len(rows), 3)
        norms = next(r for r in rows if r['tipo'] == 'Normas Subsidiarias')
        self.assertEqual(len(norms['documentos']), 3)
        ed = next(r for r in rows if r['tipo'] == 'Estudio de detalle')
        self.assertEqual(len(ed['documentos']), 3)
        self.assertEqual(ed['fecha_publicacion'], '2023-10-27')
        self.assertEqual(ed['fecha_acuerdo'], '2023-10-11')
        self.assertEqual(ed['fecha_aprob'], '2023-10-11')
        mp = next(r for r in rows if r['tipo'] == 'Modificación puntual')
        self.assertEqual(mp['fecha_publicacion'], '2025-08-06')
        self.assertIsNone(mp['fecha_aprob'])
        self.assertIsNone(mp['fase'])
        for row in rows:
            self.assertIsNone(row['fecha'])
            self.assertIsNone(row['lat'])
            self.assertIsNone(row['lon'])
            self.assertFalse(row['publication_ready'])
            self.assertEqual(row['source_entity_type'], 'documento')
            self.assertEqual(row['codigo_ine'], '16203')

    def test_separate_instruments_and_stable_ids(self):
        root, pages = fixtures()
        root = root.replace('Estudios de Detalle ( 3 )', 'Estudios de Detalle ( 4 )')
        pages[ED] = pages[ED].replace('</main>', doc('other', 'URB ED MANZANA OTRA planos') + '</main>')
        rows = parse_inventory(root, pages)
        self.assertEqual(len(rows), 4)
        self.assertEqual(len({r['id'] for r in rows}), 4)
        original = {r['titulo']: r['id'] for r in parse_inventory(*fixtures())}
        self.assertTrue(all(r['id'] == original[r['titulo']] for r in rows if r['titulo'] in original))

    def test_incomplete_and_changed_sources_fail(self):
        root, pages = fixtures()
        for changed_root, changed_pages in [('', pages), (root, {}),
                (root, {**pages, ED: page('')}),
                (root, {**pages, ED: pages[ED].replace('</main>', '<a rel="next">Next</a></main>')}),
                (root, {**pages, MP: page(doc('form', 'Solicitud de licencia urbanística'))})]:
            with self.subTest(changed_pages=changed_pages), self.assertRaises(ValueError):
                parse_inventory(changed_root, changed_pages)

    def test_manifest_and_disabled_licences(self):
        manifest = load_manifest('tarancon')
        raw = load_yaml(manifest.path)
        self.assertEqual((manifest.nombre, manifest.provincia, raw['codigo_ine']), ('Tarancón', 'Cuenca', '16203'))
        self.assertTrue(raw['schedule']['enabled'])
        self.assertFalse(raw['geocode']['jitter_missing'])
        self.assertFalse(manifest.licencias.enabled)
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'licencias.jsonl'
            result = TaranconAyuntamientoAdapter('tarancon').backfill_licencias(output)
            self.assertEqual(result['status'], 'disabled')
            self.assertEqual(output.read_text(), '')

    def test_jccm_inventory_identity_and_dates(self):
        row = parse_jccm_inventory(jccm_inventory(), 1)[0]
        self.assertEqual(row['id'], 'tarancon-proy-16203-nnss-b')
        self.assertEqual(row['fecha_aprob'], '1999-05-04')
        self.assertEqual(row['fecha_actualizacion_catalogo'], '2024-03-11')
        self.assertIsNone(row['fecha'])
        self.assertIsNone(row['fecha_publicacion'])
        self.assertFalse(row['publication_ready'])
        self.assertEqual(row['codigo_ine'], '16203')

    def test_jccm_rejects_wrong_or_truncated_inventory(self):
        for field, value in [('COD_INE', '16001'), ('COD_PROV', '45'), ('MUNICIPIO', 'Cuenca'),
                             ('DESCARGA', 'https://example.org/file.zip'), ('PLAN_', 'POM')]:
            with self.subTest(field=field):
                payload = jccm_inventory()
                payload['features'][0]['attributes'][field] = value
                with self.assertRaises(ValueError):
                    parse_jccm_inventory(payload, 1)
        with self.assertRaises(ValueError):
            parse_jccm_inventory(jccm_inventory(), 2)
        with self.assertRaises(ValueError):
            parse_jccm_inventory({**jccm_inventory(), 'exceededTransferLimit': True}, 1)

    def test_jccm_archive_keeps_real_pdfs_and_skips_templates(self):
        documents = parse_jccm_archive(jccm_archive())
        self.assertEqual(len(documents), 1)
        self.assertEqual(documents[0]['titulo'], 'diligencia.pdf')
        self.assertEqual(documents[0]['url'], ARCHIVE)
        with self.assertRaises(ValueError):
            parse_jccm_archive(jccm_archive(extra='16203_TARANCON/nota.txt'))
        empty = io.BytesIO()
        with zipfile.ZipFile(empty, 'w') as archive:
            archive.writestr('16203_TARANCON/2_Otros Planes/AAAA-MM-DD ED NOMBRE/plantilla.pdf', b'%PDF')
        with self.assertRaises(ValueError):
            parse_jccm_archive(empty.getvalue())

    def test_unreachable_sede_falls_back_to_jccm(self):
        adapter = TaranconAyuntamientoAdapter('tarancon')
        responses = [
            json.dumps({'count': 1}).encode(),
            json.dumps(jccm_inventory()).encode(),
            jccm_archive(),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'proyectos.jsonl'
            with patch.object(adapter, '_municipal_rows', side_effect=requests.exceptions.SSLError('UNEXPECTED_EOF')), \
                    patch.object(adapter, '_fetch_jccm', side_effect=responses):
                result = adapter.update_proyectos(output, Path(tmp) / 'state.json')
            rows = [json.loads(line) for line in output.read_text().splitlines()]
            self.assertEqual(result['fallback'], 'municipal_tls')
            self.assertEqual(result['rows'], 1)
            self.assertEqual(len(rows[0]['documentos']), 1)

    def test_http_error_from_reachable_sede_is_not_replaced(self):
        adapter = TaranconAyuntamientoAdapter('tarancon')
        error = requests.HTTPError('403 Client Error')
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'proyectos.jsonl'
            with patch.object(adapter, '_municipal_rows', side_effect=error), \
                    patch.object(adapter, '_jccm_rows') as fallback:
                with self.assertRaises(requests.HTTPError):
                    adapter.backfill_proyectos(output)
            fallback.assert_not_called()
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
