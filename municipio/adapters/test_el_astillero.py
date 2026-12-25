import unittest
from unittest.mock import Mock, patch
from municipio.adapters.el_astillero import (
    TABS, build_record, fetch_inventory, is_interstitial, parse_inventory, SETTINGS,
)

PAGE = 'https://www.astillero.es/servicios/urbanismo'


def inventory(extra=''):
    buttons = ''.join(f'<button type="button" data-filtro="{name}">Tab</button>' for name in TABS)
    docs = {
        'seccion-normativa-urbanistica': '<a href="/sites/default/files/2026-11/TITULO01.pdf">Título I</a>'
        '<a href="https://boc.cantabria.es/boces/verAnuncioAction.do?idAnuBlob=13819">Corrección de errores</a>',
        'seccion-anexos': '<a href="/sites/default/files/2026-11/AA01_10.pdf">Ámbitos</a>',
        'seccion-memoria': '<a href="/sites/default/files/2026-11/MEMORIA.pdf">Memoria</a>',
        'seccion-ordenanzas': '<a href="/sites/default/files/2026-11/MORERO%20ORDENANZA%201.pdf">Ordenanza 1</a>',
    }
    sections = '<div class="seccion-planos"><img src="/sites/default/files/mapa.gif" alt=""></div>'
    sections += ''.join(f'<div class="{name}">{body}</div>' for name, body in docs.items())
    return f'<nav class="tabs-nav">{buttons}</nav>{sections}{extra}'


class AstilleroTest(unittest.TestCase):
    def test_tabs_keep_plan_documents_and_skip_licence_forms(self):
        html = inventory('<a href="/sites/default/files/2026-11/modelo_obra_menor_2026.pdf">Impreso (PDF)</a>')
        docs = parse_inventory(html, PAGE)
        self.assertEqual(len(docs), 5)
        self.assertTrue(all(doc['pagina_inventario'] == PAGE for doc in docs))
        self.assertFalse(any('modelo_obra_menor' in doc['url'] for doc in docs))
        record = build_record(docs)
        self.assertIn('Normas Subsidiarias', record['titulo'])
        self.assertEqual(record['url'], SETTINGS['url'])
        self.assertFalse(record['publication_ready'])
        self.assertEqual(record['geometry_status'], 'unavailable')
        for name in ('fecha_aprob', 'fase', 'geometry', 'lat', 'lon'):
            self.assertNotIn(name, record)

    def test_duplicate_document_url_collapses(self):
        html = inventory().replace(
            'MEMORIA.pdf">Memoria</a>',
            'MEMORIA.pdf">Memoria</a><a href="/sites/default/files/2026-11/MEMORIA.pdf">Memoria</a>',
        )
        titles = [doc['titulo'] for doc in parse_inventory(html, PAGE)]
        self.assertEqual(titles.count('Memoria'), 1)

    def test_changed_tabs_unexpected_links_and_empty_sections_fail(self):
        cases = [
            inventory().replace('seccion-ordenanzas"', 'seccion-decretos"', 1).replace(
                'data-filtro="seccion-ordenanzas"', 'data-filtro="seccion-decretos"'),
            inventory().replace('</div>', '<a href="https://example.org/form.pdf">Form</a></div>', 1),
            inventory().replace('<a href="/sites/default/files/2026-11/MEMORIA.pdf">Memoria</a>', ''),
            '<nav class="tabs-nav"></nav><div>Contacts</div>',
        ]
        for html in cases:
            with self.subTest(html=html[:80]), self.assertRaises(ValueError):
                parse_inventory(html, PAGE)

    def test_interstitial_is_not_a_tab_change(self):
        wait_page = '<html><head><title>One moment, please...</title></head><body></body></html>'
        self.assertTrue(is_interstitial(wait_page))
        self.assertFalse(is_interstitial(inventory()))

    def test_fetch_retries_interstitial_then_reads_inventory(self):
        wait = Mock(status_code=200, url=PAGE, text='<title>One moment, please...</title>')
        wait.raise_for_status = Mock()
        ready = Mock(status_code=200, url=PAGE, text=inventory())
        ready.raise_for_status = Mock()
        session = Mock()
        session.get.side_effect = [wait, ready]
        with patch('municipio.adapters.el_astillero.time.sleep') as sleeper:
            response = fetch_inventory(session)
        self.assertEqual(response.text, inventory())
        self.assertEqual(session.get.call_count, 2)
        sleeper.assert_called_once()

    def test_fetch_fails_when_interstitial_persists(self):
        wait = Mock(status_code=200, url=PAGE, text='<title>One moment, please...</title>')
        wait.raise_for_status = Mock()
        session = Mock()
        session.get.return_value = wait
        with patch('municipio.adapters.el_astillero.time.sleep'):
            with self.assertRaisesRegex(ValueError, 'interstitial'):
                fetch_inventory(session)
        self.assertEqual(session.get.call_count, 4)
