import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from municipio.adapters.utebo import (
    UteboAyuntamientoAdapter, icearagon_record, icearagon_year, parse_projects,
)
class TestUtebo(unittest.TestCase):
 def test_document_filter_and_dedup(self):
  h='<a href="/plan.pdf">Está publicado el Plan General de Ordenación Urbana (PGOU)</a>'
  r=parse_projects(h+h+'<a href="/form.pdf">Solicitud de licencia</a>')
  self.assertEqual(len(r),1)
  self.assertIsNone(r[0]['fecha'])
  self.assertIsNone(r[0]['lat'])

 def test_pgou_page_keeps_the_published_pdf_and_skips_the_checklist(self):
  page = 'https://www.utebo.es/plan-general-de-ordenacion-urbana'
  html = (
   '<a href="/sites/default/files/pgou_utebo_refundido_2011_dga.pdf">PLAN GENERAL DE ORDENACIÓN URBANA.pdf</a>'
   '<li>50. Está publicado el Plan General de Ordenación Urbana (PGOU)</li>'
   '<a href="/como-consulto-el-plan-general-de-ordenacion-urbana">¿Cómo consulto el Plan General de Ordenación Urbana?</a>'
  )
  rows = parse_projects(html, page)
  self.assertEqual(len(rows), 1)
  self.assertEqual(rows[0]['url'], page)
  self.assertEqual(
   rows[0]['documentos'][0]['url'],
   'https://www.utebo.es/sites/default/files/pgou_utebo_refundido_2011_dga.pdf',
  )
  self.assertIsNone(rows[0]['fecha'])

 def test_unreachable_town_site_reads_icearagon_soil_layer(self):
  html = (
   '<title>ICEARAGON &gt; Geodatos del municipio Utebo (Zaragoza)</title>'
   'Planeamiento Urbanístico del Municipio de Utebo: Clasificación de suelo, Uso global. '
   '( Fecha: 2024. Escala: 15000)'
  )
  self.assertEqual(icearagon_year(html), '2024')
  adapter = UteboAyuntamientoAdapter('utebo', {})
  timeout = URLError('The handshake operation timed out')
  with patch.object(adapter, '_load_page', side_effect=timeout), patch.object(
   adapter, '_read', side_effect=[(html.encode(), None), (b'PK\x03\x04', '27922')],
  ):
   with tempfile.TemporaryDirectory() as folder:
    stats = adapter.backfill_proyectos(Path(folder) / 'proyectos.jsonl')
    written = (Path(folder) / 'proyectos.jsonl').read_text(encoding='utf-8')
  self.assertEqual(stats['rows'], 1)
  self.assertIn('icearagon.aragon.es', stats['source'])
  self.assertIn('URLError', stats['municipal_error'])
  self.assertIn('utebo-proy-', written)
  self.assertIn('2024', written)
  row = icearagon_record('2024')
  self.assertFalse(row['publication_ready'])
  self.assertIsNone(row['geometry'])
  self.assertEqual(row['source'], 'icearagon')

 def test_http_error_does_not_replace_the_municipal_inventory(self):
  adapter = UteboAyuntamientoAdapter('utebo', {})
  with patch.object(adapter, '_load_page', side_effect=HTTPError('https://www.utebo.es', 403, 'Forbidden', hdrs=None, fp=None)), patch.object(
   adapter, '_icearagon_row', side_effect=AssertionError('fallback'),
  ):
   with self.assertRaises(HTTPError):
    adapter.backfill_proyectos(Path('unused.jsonl'))

 def test_changed_ficha_is_not_emitted(self):
  with self.assertRaises(ValueError):
   icearagon_year('<title>Geodatos del municipio Utebo</title> sin la capa')
