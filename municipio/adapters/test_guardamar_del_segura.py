import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from municipio.adapters.guardamar_del_segura import (
    INVENTORY, GuardamarDelSeguraAyuntamientoAdapter, collect_planning, parse_directory, record,
)


def post(title='Finalizan las obras de reforma de la Biblioteca Municipal', **extra):
    return {'id': 123, 'title': {'rendered': title}, 'content': {'rendered': '<p>Obras ejecutadas en la biblioteca municipal.</p>'}, 'link': 'https://www.guardamardelsegura.es/2026/10/01/reforma-biblioteca/', 'date': '2026-10-01T09:30:00', **extra}


class LaUnionTest(unittest.TestCase):
    def test_real_announcement_semantics(self):
        row = record(post())
        self.assertEqual(row['fecha_publicacion'], '2026-10-01')
        self.assertEqual(row['origen'], 'comunicado_municipal')
        self.assertFalse(row['publication_ready'])
        for field in ('lat', 'lon', 'geometry', 'fecha_aprob', 'fase', 'fecha'):
            self.assertNotIn(field, row)

    def test_noise_forms_and_staging_excluded(self):
        for title in ('Exposición de obras de Paco Conesa', 'Formulario licencia de obras', 'El Ayuntamiento exige obras de mejora de la carretera', 'Obras y proyectos del municipio'):
            self.assertIsNone(record(post(title)))
        self.assertIsNone(record(post(link='https://staging.www.guardamardelsegura.es/2026/10/01/reforma/')))
        self.assertIsNone(record(post(link='https://www.guardamardelsegura.es/')))

    def test_missing_date_not_invented(self):
        self.assertNotIn('fecha_publicacion', record(post(date='bad')))

    def test_pagination_dedup_and_bounded_coverage(self):
        adapter = GuardamarDelSeguraAyuntamientoAdapter('guardamar-del-segura', {'max_pages': 2})
        with patch.object(adapter, '_fetch', side_effect=[([post()], 2), ([post(), post(id=124)], 2)]), patch('municipio.adapters.guardamar_del_segura.time.sleep'):
            with tempfile.TemporaryDirectory() as folder:
                output = Path(folder) / 'projects.jsonl'
                stats = adapter.backfill_proyectos(output)
                self.assertEqual(stats['written'], 2)
                self.assertFalse(stats['truncated'])
                self.assertEqual(len([json.loads(line) for line in output.read_text().splitlines()]), 2)
        with patch.object(adapter, '_fetch', return_value=([post()], 3)), patch('municipio.adapters.guardamar_del_segura.time.sleep'):
            with self.assertRaisesRegex(RuntimeError, 'cap reached'):
                adapter._collect()
        with patch.object(adapter, '_fetch', return_value=([], 1)):
            with self.assertRaises(RuntimeError):
                adapter._collect()


def index(*links):
    return (
        '<h1 id="indextitle">Index of /2 ALICANTE/03076 GUARDAMAR DEL SEGURA/</h1>'
        '<table id="indexlist">' + ''.join(
            f'<tr><td class="indexcolname"><a href="{href}">{label}</a></td></tr>'
            for href, label in links
        ) + '</table>'
    )


class GuardamarPlanningTests(unittest.TestCase):
    def tree(self):
        section = INVENTORY + 'P.%20GENERAL/'
        instrument = section + '03076-1000%20PLAN%20GENERAL/'
        approval = instrument + '1%20APROBACION/'
        return {
            INVENTORY: index(('P.%20GENERAL/', 'P. GENERAL/')),
            section: index(('03076-1000%20PLAN%20GENERAL/', '03076-1000 PLAN GENERAL/')),
            instrument: index(
                ('1%20APROBACION/', '1 APROBACION/'),
                ('Thumbs.db', 'Thumbs.db'),
                ('certificado.pdf', 'Certificado registro.pdf'),
            ),
            approval: index(('BOP.pdf', 'Publicación BOP.pdf')),
        }

    def test_groups_register_documents_without_dates_or_geometry(self):
        rows, pages = collect_planning(self.tree().__getitem__)
        self.assertEqual(len(pages), 4)
        self.assertEqual(rows[0]['registro_autonomico_id'], '03076-1000')
        self.assertEqual(len(rows[0]['documentos']), 2)
        self.assertTrue(all(doc['titulo'] != 'Thumbs.db' for doc in rows[0]['documentos']))
        self.assertIsNone(rows[0]['fecha_aprob'])
        self.assertIsNone(rows[0]['geometry'])
        self.assertFalse(rows[0]['publication_ready'])

    def test_rejects_other_municipality_and_pagination(self):
        with self.assertRaises(ValueError):
            parse_directory(index(('https://example.org/a.pdf', 'A.pdf')), INVENTORY)
        with self.assertRaises(ValueError):
            parse_directory(index(('?page=2', 'Next')), INVENTORY)

    def test_dead_site_falls_back_and_live_news_does_not(self):
        adapter = GuardamarDelSeguraAyuntamientoAdapter('guardamar-del-segura', {})
        tree = self.tree()
        with patch.object(adapter, '_fetch', side_effect=TimeoutError('timed out')), patch.object(
            adapter, '_fetch_inventory', side_effect=lambda url: tree[url],
        ):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.backfill_proyectos(Path(folder) / 'proyectos.jsonl')
        self.assertEqual(stats['written'], 1)
        self.assertEqual(stats['documents'], 2)
        self.assertIn('TimeoutError', stats['municipal_error'])
        with patch.object(adapter, '_fetch', return_value=([post()], 1)), patch.object(
            adapter, '_fetch_inventory', side_effect=AssertionError('inventory'),
        ), patch('municipio.adapters.guardamar_del_segura.time.sleep'):
            with tempfile.TemporaryDirectory() as folder:
                stats = adapter.backfill_proyectos(Path(folder) / 'proyectos.jsonl')
        self.assertEqual(stats['written'], 1)
        self.assertNotIn('source', stats)


if __name__ == '__main__':
    unittest.main()
