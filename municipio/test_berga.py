import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import requests

from municipio.adapters.berga import (
    BergaAyuntamientoAdapter,
    LANDING,
    SOURCE,
    TITLE,
    parse_projects,
    parse_rpuc_planning,
)
from municipio.adapters.registry import load_portal_adapter
from municipio.manifest import load_manifest, load_yaml
from municipio.onboarding_snapshot import reviewed_records


def _payload(rows, totals=None):
    return {'totals': len(rows) if totals is None else totals, 'llistat': rows}


BERGA_ROW = {
    'codi': '209858',
    'municipi': 'Berga',
    'instrumentca': "Pla d'ordenació urbanística municipal",
    'tema': "Pla d'ordenació urbanística municipal",
    'vigencia': 'SI',
    'data': '2005-03-11 00:00:00.0',
    'nomComplet': '2004 / 012000 / B',
}

OTHER_ROW = {
    'codi': '232528',
    'municipi': 'Solsona',
    'instrumentca': 'Pla territorial general',
    'tema': 'Pla territorial de les Comarques Centrals',
    'vigencia': 'SI',
    'data': '2010-05-12 00:00:00.0',
}


# Small representative archive, intentionally independent of live network access.
ARCHIVE = """<html><body><b>POUM<br>PLA D'ORDENACIÓ URBANÍSTICA MUNICIPAL DE BERGA</b>
<a href="altres/dogc.pdf">APROVACI&Oacute; DEFINITIVA<br>DOGC 4341 - 11/03/2005</a>
<a href="memoria/memoria.pdf">Memòria</a>
<a href="fitxes/pmu.pdf">Plans de Millora Urbana</a>
<a href="normes/normes.pdf">Normes urbanístiques</a>
<table><tr><td>1.- Estructura general</td><td><a href="planols/01.pdf">195 Kb</a></td></tr></table>
</body></html>"""


class BergaParserTests(unittest.TestCase):
    def test_groups_components_and_preserves_provenance(self):
        rows = parse_projects(ARCHIVE)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['codigo_ine'], '08022')
        self.assertEqual(len(row['documentos']), 5)
        doc = row['documentos'][-1]
        self.assertEqual(doc['url'], SOURCE.rsplit('/', 1)[0] + '/planols/01.pdf')
        self.assertIn('Estructura general', doc['contexto_fuente'])
        self.assertEqual(doc['inventory_url'], SOURCE)
        self.assertIsNone(row['geometry'])
        self.assertIsNone(row['lat'])
        self.assertFalse(row['publication_ready'])

    def test_publication_is_not_approval_or_agreement(self):
        row = parse_projects(ARCHIVE)[0]
        self.assertEqual(row['fecha_publicacion'], '2005-03-11')
        for key in ('fecha', 'fecha_acuerdo', 'fecha_aprob'):
            self.assertIsNone(row[key])
        self.assertIsNone(parse_projects(ARCHIVE.replace(' - 11/03/2005', ''))[0]['fecha_publicacion'])

    def test_legacy_multiline_labels(self):
        html = ARCHIVE.replace('DEFINITIVA', '\r\n       DEFINITIVA').replace('DOGC 4341', 'DOGC\r\n  4341')
        self.assertEqual(parse_projects(html)[0]['fecha_publicacion'], '2005-03-11')

    def test_duplicate_links_are_not_duplicate_instruments(self):
        duplicate = ARCHIVE + '<a href="normes/normes.pdf">Normes</a>'
        self.assertEqual(len(parse_projects(duplicate)[0]['documentos']), 5)
        self.assertEqual(parse_projects(duplicate)[0]['id'], parse_projects(ARCHIVE)[0]['id'])

    def test_forms_news_and_navigation_are_not_plans(self):
        for html in ('<a href="poum">POUM</a>', '<h1>Tràmit de llicència</h1>',
                     '<h1>Berga licita obres</h1>', '<form>Login</form>'):
            with self.subTest(html=html), self.assertRaises(ValueError):
                parse_projects(html)

    def test_incomplete_or_conflicting_inventory_fails(self):
        for html in (ARCHIVE.replace('planols/01.pdf', 'altres/01.pdf'),
                     ARCHIVE.replace('APROVACI&Oacute; DEFINITIVA', 'Avís'),
                     ARCHIVE + '<a href="altres/other.pdf">APROVACIÓ DEFINITIVA DOGC 9999 - 12/03/2005</a>',
                     ARCHIVE.replace('11/03/2005', '31/02/2005')):
            with self.subTest(html=html), self.assertRaises(ValueError):
                parse_projects(html)

    def test_continuation_or_external_document_is_never_silently_dropped(self):
        for extra in ('<a rel="next" href="?page=2">Següent</a>',
                      '<a href="page2.htm">2</a>', '<iframe src="documents"></iframe>',
                      '<a href="https://example.org/doc.pdf">Document</a>',
                      '<a href="../../outside.pdf">Document</a>'):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                parse_projects(ARCHIVE + extra)

    def test_backfill_and_update_write_same_complete_snapshot(self):
        adapter = BergaAyuntamientoAdapter('berga')
        landing = f'<a href="{SOURCE}">POUM</a>'
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'proyectos.jsonl'
            with patch.object(adapter, '_fetch', side_effect=[(landing, {}), (ARCHIVE, {})] * 2):
                result = adapter.backfill_proyectos(output)
                first = output.read_text()
                adapter.update_proyectos(output, Path(directory) / 'state.json')
            self.assertEqual(first, output.read_text())
            self.assertEqual(result['rows'], 1)
            self.assertEqual(len(json.loads(first)['documentos']), 5)
            self.assertFalse((Path(directory) / 'state.json').exists())

    def test_changed_landing_fails_before_output(self):
        adapter = BergaAyuntamientoAdapter('berga')
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'proyectos.jsonl'
            with patch.object(adapter, '_fetch', return_value=('<h1>Login</h1>', {})):
                with self.assertRaises(ValueError):
                    adapter.backfill_proyectos(output)
            self.assertFalse(output.exists())

    def test_manifest_loads_and_disables_licences(self):
        manifest = load_manifest('berga')
        raw = load_yaml(manifest.path)
        self.assertEqual(raw['codigo_ine'], '08022')
        self.assertEqual(manifest.provincia, 'Barcelona')
        self.assertTrue(raw['schedule']['enabled'])
        self.assertFalse(raw['geocode']['jitter_missing'])
        self.assertFalse(manifest.licencias.enabled)
        adapter = load_portal_adapter(manifest)
        self.assertIsInstance(adapter, BergaAyuntamientoAdapter)
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / 'licencias.jsonl'
            result = adapter.backfill_licencias(out)
            self.assertEqual(result['rows'], 0)
            self.assertEqual(out.read_text(), '')

    def test_rpuc_keeps_only_berga_and_rejects_incomplete_pages(self):
        rows = parse_rpuc_planning(_payload([BERGA_ROW, OTHER_ROW]))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['id'], 'berga-rpuc-209858')
        self.assertEqual(rows[0]['codigo_ine'], '08022')
        self.assertEqual(rows[0]['fecha'], '2005-03-11')
        self.assertEqual(len(reviewed_records(Path('proyectos.jsonl'), rows)), 1)
        with self.assertRaises(ValueError):
            parse_rpuc_planning(_payload([BERGA_ROW], totals=2))

    def test_unreachable_town_site_reads_rpuc(self):
        adapter = BergaAyuntamientoAdapter('berga')
        error = requests.exceptions.SSLError('SSL: UNEXPECTED_EOF_WHILE_READING')
        with patch.object(adapter, '_municipal_rows', side_effect=error), patch.object(
            adapter, '_fetch_rpuc', return_value=_payload([BERGA_ROW, OTHER_ROW])
        ):
            with tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / 'proyectos.jsonl'
                stats = adapter.update_proyectos(output, Path(directory) / 'state.json')
                written = output.read_text(encoding='utf-8')
        self.assertEqual(stats['rows'], 1)
        self.assertEqual(stats['fallback'], 'municipal_tls')
        self.assertIn('berga-rpuc-209858', written)
        self.assertNotIn('232528', written)

    def test_http_error_does_not_replace_the_municipal_inventory(self):
        adapter = BergaAyuntamientoAdapter('berga')
        forbidden = requests.HTTPError('403 Client Error: Forbidden')
        with patch.object(adapter, '_municipal_rows', side_effect=forbidden), patch.object(
            adapter, '_rpuc_rows', side_effect=AssertionError('fallback')
        ):
            with self.assertRaises(requests.HTTPError):
                adapter.backfill_proyectos(Path('unused.jsonl'))

    def test_municipal_inventory_is_kept_when_the_town_site_responds(self):
        adapter = BergaAyuntamientoAdapter('berga')
        municipal = [{
            'id': 'berga-poum-example',
            'titulo': TITLE,
            'documentos': [{'url': SOURCE}],
        }]
        meta = {'status': 'ok', 'rows': 1, 'publication_ready': False}
        with tempfile.TemporaryDirectory() as directory, patch.object(
            adapter, '_municipal_rows', return_value=(municipal, meta)
        ), patch.object(adapter, '_rpuc_rows', side_effect=AssertionError('fallback')):
            output = Path(directory) / 'proyectos.jsonl'
            stats = adapter.backfill_proyectos(output)
            self.assertEqual(stats['rows'], 1)
            self.assertNotIn('fallback', stats)
            self.assertIn('berga-poum-example', output.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
