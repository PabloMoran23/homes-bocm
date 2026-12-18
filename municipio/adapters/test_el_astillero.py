import unittest
from municipio.adapters.el_astillero import TABS, build_record, parse_inventory, SETTINGS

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
