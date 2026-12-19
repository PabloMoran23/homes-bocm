import unittest
from municipio.adapters.utebo import parse_projects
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
