"""Parser and traversal regressions; no network required."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bs4 import BeautifulSoup

from municipio.adapters.carlet import (
    CarletAyuntamientoAdapter, ORIGIN, PAI, PLANNING, WEB_SEED,
    action_url, make_record, merge_components, municipal_records,
    parse_entries, parse_gva_listing, parse_web_page,
)
from municipio.manifest import load_manifest


def page(content, more=''):
    return '<table class="TransparencyListPanel"><tbody>' + content + '</tbody></table>' + more


def folder(title, token):
    return f'''<tr><td><a class="exp" href="#" onclick="wicketAjaxGet('?x={token}',null)">{title}<span> ( 2 )</span></a></td></tr>'''


def doc(title, identifier):
    return f'<tr><td><a href="{ORIGIN}/preview-document/{identifier}">{title}</a></td></tr>'


class CarletTests(unittest.TestCase):
    def test_entries_exclude_generic_as_record_and_keep_provenance(self):
        html = page(folder('Expedient de modificació puntual del Pla General número 11', 'folder')
                    + doc('Certificat acord Ple 21-07-2022', 'doc')
                    + '<tr><td><a href="http://www.carlet.es/va/content/pla-general-dordenacio">Pla General</a></td></tr>')
        entries = parse_entries(BeautifulSoup(html, 'html.parser'), PLANNING)
        self.assertEqual([e['kind'] for e in entries], ['folder', 'document', 'external'])
        self.assertNotIn('( 2 )', entries[0]['titulo'])
        record = make_record(entries[0]['titulo'], PLANNING, [entries[1], entries[1]])
        self.assertEqual(len(record['documentos']), 1)
        self.assertEqual(record['documentos'][0]['titulo'], 'Certificat acord Ple 21-07-2022')
        for field in ['fecha', 'fecha_aprob', 'fecha_acuerdo', 'fecha_publicacion', 'lat', 'lon', 'fase']:
            self.assertNotIn(field, record)
        self.assertEqual(record['codigo_ine'], '46085')

    def test_reject_empty_and_unrelated(self):
        with self.assertRaises(ValueError):
            parse_entries(BeautifulSoup('<h1>Unavailable</h1>', 'html.parser'), PLANNING)
        for title in ['Sol·licitud llicència', 'Anunci licitació', 'Notícies', 'PLANEAMIENTO DE DESARROLLO']:
            with self.assertRaises(ValueError):
                make_record(title, PLANNING, [{'titulo': 'x', 'url': 'x'}])
        with self.assertRaises(ValueError):
            make_record('PP AUSIAS MARCH I', PLANNING, [])

    def test_navigation_host_guard(self):
        a = BeautifulSoup('''<a onclick="wicketAjaxGet('https://example.org/?x=y')"></a>''', 'html.parser').a
        with self.assertRaises(ValueError):
            action_url(a, PLANNING)

    def test_load_more_components(self):
        soup = BeautifulSoup(page(doc('first', 'one'), '<div class="more_results" id="more"><button onclick="wicketAjaxGet(\'?x=next\')">More</button></div>'), 'html.parser')
        xml = '''<?xml version="1.0"?><ajax-response><evaluate>ignored()</evaluate>
          <component id="row2"><![CDATA[<tr id="row2"><td><a href="/preview-document/two">second</a></td></tr>]]></component>
          <component id="more"><![CDATA[<div id="more" style="display:none"></div>]]></component></ajax-response>'''
        merge_components(soup, xml)
        self.assertEqual(len(parse_entries(soup, PLANNING)), 2)
        self.assertIsNone(soup.select_one('.more_results button'))

    def test_folder_follows_pagination(self):
        adapter = CarletAyuntamientoAdapter('carlet')
        more = '<div class="more_results" id="more"><button onclick="wicketAjaxGet(\'?x=next\')">More</button></div>'
        first = type('Response', (), {'url': PLANNING, 'text': page(doc('one', 'one'), more)})()
        second = type('Response', (), {'url': ORIGIN + '/?x=next', 'text': '''<?xml version="1.0"?><ajax-response>
          <component id="two"><![CDATA[<tr id="two"><td><a href="/preview-document/two">two</a></td></tr>]]></component>
          <component id="more"><![CDATA[<div id="more"></div>]]></component></ajax-response>'''})()
        with patch.object(adapter, '_fetch', side_effect=[first, second]) as fetch:
            _, entries = adapter._folder(None, PLANNING)
        self.assertEqual(len(entries), 2)
        self.assertEqual(fetch.call_count, 2)

    def test_traversal_groups_documents_and_skips_empty(self):
        adapter = CarletAyuntamientoAdapter('carlet')
        a = ORIGIN + '/transparency/398a1626-e2c6-4507-8e49-4fd15073faaa/'
        b = ORIGIN + '/transparency/c4627a6b-a285-455c-8efd-f684234edf5b/'
        def listing(session, url):
            return {
                PLANNING: (PLANNING, [{'kind': 'folder', 'titulo': 'PP AUSIAS MARCH II', 'url': a},
                                      {'kind': 'folder', 'titulo': 'PP AUSIAS MARCH I', 'url': b}]),
                a: (a, [{'kind': 'document', 'titulo': 'Plan', 'url': 'document-a'},
                         {'kind': 'document', 'titulo': 'Acuerdo', 'url': 'document-b'}]),
                b: (b, []),
                PAI: (PAI, [{'kind': 'document', 'titulo': 'Urbanización', 'url': 'document-c'}]),
            }[url]
        with tempfile.TemporaryDirectory() as directory, patch.object(adapter, '_folder', side_effect=listing):
            out = Path(directory) / 'proyectos.jsonl'
            report = adapter.backfill_proyectos(out)
            rows = [json.loads(line) for line in out.read_text().splitlines()]
        self.assertEqual(report['count'], 2)
        self.assertEqual([len(r['documentos']) for r in rows], [2, 1])
        self.assertEqual(rows[1]['documentos'][0]['url'], 'document-c')
        self.assertEqual(report['excluded'][0]['reason'], 'empty instrument folder')

    def test_failure_does_not_overwrite_output(self):
        adapter = CarletAyuntamientoAdapter('carlet')
        with tempfile.TemporaryDirectory() as directory, patch.object(adapter, '_folder', side_effect=ValueError('unavailable')):
            out = Path(directory) / 'proyectos.jsonl'
            out.write_text('previous\n')
            with self.assertRaises(ValueError):
                adapter.backfill_proyectos(out)
            self.assertEqual(out.read_text(), 'previous\n')

    def test_manifest_and_disabled_licences(self):
        manifest = load_manifest('carlet')
        self.assertEqual(manifest.provincia, 'Valencia')
        self.assertFalse(manifest.licencias.enabled)
        self.assertEqual(manifest.portal.adapter, 'municipio.adapters.carlet:CarletAyuntamientoAdapter')
        with self.assertRaises(NotImplementedError):
            CarletAyuntamientoAdapter('carlet').backfill_licencias(Path('unused'))

    def test_web_page_keeps_literal_attachment_titles(self):
        html = '''
        <div class="node node--view-mode-full node--id-14827">
          <h2>Modificació Puntual Nº 4</h2>
          <div class="field-node--body"><p>Sense PDF al cos</p></div>
          <div class="field-name-field-adjuntos">
            <a href="/sites/www.carlet.es/files/Modificaci%C3%B3%20puntual%20n%C3%BAmero%204.pdf">Expedient de modificació puntual</a>
            <a href="http://www.carlet.es/sites/www.carlet.es/files/edicto%20aprobaci%C3%B3n%20definitiva_1.pdf">Edicte aprovació definitiva</a>
          </div>
        </div>
        <a href="/va/pagina/modificacio-puntual-no-5">Modificació Puntual Nº5</a>
        '''
        page = parse_web_page(html, 'https://www.carlet.es/va/pagina/modificacio-puntual-no-4')
        self.assertEqual(page['titulo'], 'Modificació Puntual Nº 4')
        self.assertEqual(page['node_id'], 'node--id-14827')
        self.assertEqual(
            [doc['titulo'] for doc in page['documentos']],
            ['Expedient de modificació puntual', 'Edicte aprovació definitiva'],
        )
        self.assertTrue(page['documentos'][1]['url'].startswith('https://www.carlet.es/'))
        self.assertIn('https://www.carlet.es/va/pagina/modificacio-puntual-no-5', page['links'])

    def test_municipal_records_split_partial_plans_and_skip_empty_pages(self):
        pages = [
            parse_web_page(
                '''<div class="node node--view-mode-full node--id-1"><h2>Documents amb Eficàcia Normativa</h2>
                <div class="field-node--body">
                  <a href="/sites/www.carlet.es/files/documentos/PGO/2-NORMAS-URBANISTICAS.pdf">Normes</a>
                  <a href="/sites/www.carlet.es/files/users/user255/PP%20AUSIAS%20MARCH%20I.pdf">PP I</a>
                  <a href="/sites/www.carlet.es/files/users/user255/PLAN%20PARCIAL%20AUSIAS%20MARCH%20II%20MODIFICADO.pdf">PP II</a>
                </div></div>''',
                'https://www.carlet.es/va/pagina/documents-eficacia-normativa',
            ),
            parse_web_page(
                '''<div class="node node--view-mode-full node--id-2"><h2>Modificació puntual Nº 6</h2>
                <div class="field-node--body"><p>Sense documents</p></div></div>''',
                'https://www.carlet.es/va/content/modificacio-puntual-no-6',
            ),
            parse_web_page(
                '''<div class="node node--view-mode-full node--id-3"><h2>Modificació Puntual Nº 1</h2>
                <div class="field-node--body">
                  <a href="http://www.carlet.es/sites/carlet.es/files/documentos/PGO/Modificaci%C3%B3n%20puntual%20n%C3%BAmero%201.pdf">pdf</a>
                </div></div>''',
                'https://www.carlet.es/va/content/modificacio-puntual-no-1',
            ),
        ]
        rows = municipal_records(pages)
        titles = [row['titulo'] for row in rows]
        self.assertEqual(titles[0], "Pla General d'Ordenació")
        self.assertIn('PP AUSIAS MARCH I', titles)
        self.assertIn('PP AUSIAS MARCH II', titles)
        self.assertIn('Modificació Puntual Nº 1', titles)
        self.assertNotIn('Modificació puntual Nº 6', titles)
        pgo = next(row for row in rows if row['titulo'] == "Pla General d'Ordenació")
        self.assertEqual(len(pgo['documentos']), 1)
        self.assertEqual(pgo['origen'], 'web_municipal_pgo')
        self.assertEqual(pgo['inventory_url'], WEB_SEED)

    def test_gva_listing_reads_instrument_folders(self):
        html = '''
        <a href="?C=N;O=D">Name</a>
        <a href="46085-1000%20PLAN%20GENERAL%202005%200142/">46085-1000 PLAN GENERAL 2005 0142/</a>
        <a href="46085-1100%20PGMOD%20N%ba9/">46085-1100 PGMOD Nº9/</a>
        '''
        entries = parse_gva_listing(
            html,
            'https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46085%20CARLET/1%20P.%20GENERAL/',
        )
        self.assertEqual([entry['titulo'] for entry in entries], [
            '46085-1000 PLAN GENERAL 2005 0142',
            '46085-1100 PGMOD Nº9',
        ])
        self.assertTrue(all(entry['folder'] for entry in entries))

    def test_sede_tls_failure_uses_documented_fallback(self):
        adapter = CarletAyuntamientoAdapter('carlet')
        fallback = [{
            'id': 'carlet-plan-fallback',
            'titulo': "Pla General d'Ordenació",
            'documentos': [{'titulo': 'Normes', 'url': 'https://www.carlet.es/pgo.pdf'}],
        }]
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(adapter, '_sede_rows', side_effect=__import__('requests').exceptions.SSLError('EOF')), \
                patch.object(adapter, '_fallback_rows', return_value=(fallback, [])):
            out = Path(directory) / 'proyectos.jsonl'
            report = adapter.backfill_proyectos(out)
            rows = [json.loads(line) for line in out.read_text().splitlines()]
        self.assertEqual(report['rows'], 1)
        self.assertEqual(report['fallback'], 'municipal_tls')
        self.assertEqual(rows[0]['titulo'], "Pla General d'Ordenació")

    def test_sede_http_error_is_not_replaced(self):
        adapter = CarletAyuntamientoAdapter('carlet')
        error = __import__('requests').HTTPError('403')
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(adapter, '_sede_rows', side_effect=error), \
                patch.object(adapter, '_fallback_rows') as fallback:
            out = Path(directory) / 'proyectos.jsonl'
            out.write_text('previous\n')
            with self.assertRaises(__import__('requests').HTTPError):
                adapter.backfill_proyectos(out)
            self.assertEqual(out.read_text(), 'previous\n')
            fallback.assert_not_called()


if __name__ == '__main__':
    unittest.main()
