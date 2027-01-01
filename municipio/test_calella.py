import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from municipio.adapters.calella import (
    CalellaAyuntamientoAdapter,
    parse_projects,
    parse_rpuc_planning,
    SOURCE,
)
from municipio.onboarding_snapshot import reviewed_records


def _payload(rows, totals=None):
    return {'totals': len(rows) if totals is None else totals, 'llistat': rows}


CALELLA_ROW = {
    'codi': '207993',
    'municipi': 'Calella',
    'instrumentca': "Pla d'ordenació urbanística municipal",
    'tema': "Pla d'ordenació urbanística municipal",
    'vigencia': 'SI',
    'data': '2010-05-12 00:00:00.0',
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


class CalellaTests(unittest.TestCase):
    def test_actual_listing_and_exposure_period(self):
        row=parse_projects('<li class="article-item"><a href="'+SOURCE+'/obra.html">Urbanització carrer X</a><div class="entradeta">Període 01/01/2020 al 02/02/2020</div></li>')[0]
        self.assertIsNone(row['fecha_publicacion'])
        self.assertIn('Període',row['descripcion'])
    def test_navigation_rejected(self):
        self.assertEqual(parse_projects('<a href="'+SOURCE+'/obra.html">Obra</a>'),[])

    def test_rpuc_keeps_only_calella_and_rejects_incomplete_pages(self):
        rows = parse_rpuc_planning(_payload([CALELLA_ROW, OTHER_ROW]))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['id'], 'calella-rpuc-207993')
        self.assertEqual(rows[0]['codigo_ine'], '08035')
        self.assertEqual(rows[0]['fecha'], '2010-05-12')
        self.assertEqual(len(reviewed_records(Path('proyectos.jsonl'), rows)), 1)
        with self.assertRaises(ValueError):
            parse_rpuc_planning(_payload([CALELLA_ROW], totals=2))

    def test_unreachable_town_site_reads_rpuc(self):
        adapter = CalellaAyuntamientoAdapter('calella')
        error = URLError('SSL: UNEXPECTED_EOF_WHILE_READING')
        with patch.object(adapter, '_municipal_rows', side_effect=error), patch.object(
            adapter, '_fetch_rpuc', return_value=_payload([CALELLA_ROW, OTHER_ROW])
        ):
            with tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / 'proyectos.jsonl'
                stats = adapter.update_proyectos(output, Path(directory) / 'state.json')
                written = output.read_text(encoding='utf-8')
        self.assertEqual(stats['rows'], 1)
        self.assertEqual(stats['fallback'], 'municipal_tls')
        self.assertIn('calella-rpuc-207993', written)
        self.assertNotIn('252472', written)

    def test_http_error_does_not_replace_the_municipal_inventory(self):
        adapter = CalellaAyuntamientoAdapter('calella')
        forbidden = HTTPError(SOURCE, 403, 'Forbidden', hdrs=None, fp=None)
        with patch.object(adapter, '_municipal_rows', side_effect=forbidden), patch.object(
            adapter, '_rpuc_rows', side_effect=AssertionError('fallback')
        ):
            with self.assertRaises(HTTPError):
                adapter.backfill_proyectos(Path('unused.jsonl'))

    def test_municipal_inventory_is_kept_when_the_town_site_responds(self):
        adapter = CalellaAyuntamientoAdapter('calella')
        municipal = [{
            'id': 'calella-proy-example',
            'titulo': 'Urbanització carrer X',
        }]
        with tempfile.TemporaryDirectory() as directory, patch.object(
            adapter, '_municipal_rows', return_value=municipal
        ), patch.object(adapter, '_rpuc_rows', side_effect=AssertionError('fallback')):
            output = Path(directory) / 'proyectos.jsonl'
            stats = adapter.backfill_proyectos(output)
            self.assertEqual(stats['rows'], 1)
            self.assertNotIn('fallback', stats)
            self.assertIn('Urbanització carrer X', output.read_text(encoding='utf-8'))
