import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import requests

from municipio.adapters.cardedeu import (
    CardedeuAyuntamientoAdapter,
    SETTINGS,
    parse_inventory,
    parse_rpuc_planning,
)
from municipio.onboarding_snapshot import reviewed_records


def _payload(rows, totals=None):
    return {'totals': len(rows) if totals is None else totals, 'llistat': rows}


CARDEDEU_ROW = {
    'codi': '207862',
    'municipi': 'Cardedeu',
    'instrumentca': "Pla d'ordenació urbanística municipal",
    'tema': "Pla d'ordenació urbanística municipal",
    'vigencia': 'SI',
    'data': '2007-08-30 00:00:00.0',
    'nomComplet': '2005 / 018000 / B',
}

OTHER_ROW = {
    'codi': '252472',
    'municipi': 'Barcelona',
    'instrumentca': 'Pla territorial general',
    'tema': 'Pla territorial metropolità de Barcelona',
    'vigencia': 'SI',
    'data': '2010-05-12 00:00:00.0',
}


class InventoryTest(unittest.TestCase):
    def test_actual_instrument_and_exclude_unrelated(self):
        rows = parse_inventory('<main><ul><li>Modificació POUM - <a href="https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/123">Sector Can Montells</a></li><li><a href="https://dtes.gencat.cat/rpucportal/#/consulta/cerca">Generic search</a></li></ul></main>', SETTINGS['url'])
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]['titulo'])
        self.assertFalse(rows[0]['publication_ready'])
        for field in ('fecha', 'fase', 'fecha_aprob', 'geometry', 'lat', 'lon'):
            self.assertNotIn(field, rows[0])

    def test_missing_inventory_fails(self):
        with self.assertRaises(ValueError):
            parse_inventory('<html>Service catalogue</html>', SETTINGS['url'])

    def test_context_title_and_duplicate_exp(self):
        html = '<main><ul><li>Modificació POUM - <a href="https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/123">Can Montells</a></li></ul></main>'
        rows = parse_inventory(html + html, SETTINGS['url'])
        self.assertEqual(rows[0]['titulo'], 'Modificació POUM - Can Montells')
        self.assertEqual(len(rows), 1)

    def test_rpuc_keeps_only_cardedeu_and_rejects_incomplete_pages(self):
        rows = parse_rpuc_planning(_payload([CARDEDEU_ROW, OTHER_ROW]))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['id'], 'cardedeu-rpuc-207862')
        self.assertEqual(rows[0]['codigo_ine'], '08046')
        self.assertEqual(rows[0]['fecha'], '2007-08-30')
        self.assertEqual(len(reviewed_records(Path('proyectos.jsonl'), rows)), 1)
        with self.assertRaises(ValueError):
            parse_rpuc_planning(_payload([CARDEDEU_ROW], totals=2))

    def test_unreachable_town_site_reads_rpuc(self):
        adapter = CardedeuAyuntamientoAdapter('cardedeu')
        error = requests.exceptions.SSLError('SSL: UNEXPECTED_EOF_WHILE_READING')
        with patch.object(adapter, '_municipal_rows', side_effect=error), patch.object(
            adapter, '_fetch_rpuc', return_value=_payload([CARDEDEU_ROW, OTHER_ROW])
        ):
            with tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / 'proyectos.jsonl'
                stats = adapter.update_proyectos(output, Path(directory) / 'state.json')
                written = output.read_text(encoding='utf-8')
        self.assertEqual(stats['rows'], 1)
        self.assertEqual(stats['fallback'], 'municipal_tls')
        self.assertIn('cardedeu-rpuc-207862', written)
        self.assertNotIn('252472', written)

    def test_http_error_does_not_replace_the_municipal_inventory(self):
        adapter = CardedeuAyuntamientoAdapter('cardedeu')
        forbidden = requests.HTTPError('403 Client Error: Forbidden')
        with patch.object(adapter, '_municipal_rows', side_effect=forbidden), patch.object(
            adapter, '_rpuc_rows', side_effect=AssertionError('fallback')
        ):
            with self.assertRaises(requests.HTTPError):
                adapter.backfill_proyectos(Path('unused.jsonl'))

    def test_municipal_inventory_is_kept_when_the_town_site_responds(self):
        adapter = CardedeuAyuntamientoAdapter('cardedeu')
        municipal = [{
            'id': 'cardedeu-plan-example',
            'titulo': 'Modificació POUM - Can Montells',
        }]
        with tempfile.TemporaryDirectory() as directory, patch.object(
            adapter, '_municipal_rows', return_value=municipal
        ), patch.object(adapter, '_rpuc_rows', side_effect=AssertionError('fallback')):
            output = Path(directory) / 'proyectos.jsonl'
            stats = adapter.backfill_proyectos(output)
            self.assertEqual(stats['rows'], 1)
            self.assertNotIn('fallback', stats)
            self.assertIn('Can Montells', output.read_text(encoding='utf-8'))
